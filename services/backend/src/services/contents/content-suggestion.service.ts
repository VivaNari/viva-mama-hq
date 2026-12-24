import contentModel from "../../models/content.model";
import contentSearchProfileModel from "../../models/content-search-profile.model";
import { IUser } from "../../types";
import { FlowLanguage, ISuggestedContent } from "../../types/chat.types";
import { IContent } from "../../types/content.types";
import {
    EContentProfileState,
    IContentSearchProfile,
} from "../../types/content-search-profile.types";
import { entitlementService } from "../entitlements/entitlement.service";
import { applyContentEntitlements, findVisibleContents } from "./content-access.service";
import { profileState } from "./content-search-profile.service";
import { localizeContent } from "../../utils/i18n/localizeContent";
import { contentMediaType, contentVideoUrls } from "./content-source";
import { EContentMediaType } from "../../types/content-search-profile.types";

/** A content the chatbot may suggest to this user. Sent with every chat request. */
export type TAllowedContent = { id: string; locked: boolean };

/**
 * What the chatbot may suggest to this user:
 *  1. visible to her (stage and week), exactly as the app's content list,
 *  2. with a profile that is APPROVED and still matches the content (not edited since),
 *  3. whose profile says it suits her stage (`suitableFor`),
 * each with the lock state the app would show. The chatbot never suggests outside this.
 */
export async function allowedSuggestionContents(user: IUser): Promise<TAllowedContent[]> {
    if (!user.user_category || user.current_weekdays?.weeks == null) return [];

    const visible = await findVisibleContents(user);
    if (!visible.length) return [];

    const profiles = await contentSearchProfileModel
        .find({ contentId: { $in: visible.map((c) => c._id) } })
        .lean<IContentSearchProfile[]>();
    const byContent = new Map(profiles.map((p) => [String(p.contentId), p]));

    const tier = entitlementService.resolveTier(user);
    // Entitlements are applied to the whole visible list, in order, so the free slice is
    // the same one the app shows; only then are unsuggestible items dropped.
    const gated = applyContentEntitlements(visible, tier);

    const allowed: TAllowedContent[] = [];
    gated.forEach((item, i) => {
        const content = visible[i] as IContent;
        const profile = byContent.get(String(content._id)) ?? null;
        if (profileState(content, profile) !== EContentProfileState.APPROVED) return;
        if (!profile?.suitableFor?.includes(user.user_category)) return;
        allowed.push({ id: String(content._id), locked: Boolean(item.isLocked) });
    });
    return allowed;
}

const MAX_CARDS = 2;
const MAX_LOCKED = 1;

/**
 * Turn the chatbot's content picks into cards the app can render, keeping only what
 * this turn's allowed list contained. The chatbot already applies the same rules; this
 * server owns them, so a drift there costs a card, never an article she should not see.
 *
 * The lock comes from `allowed` (this server's entitlement decision), never from the
 * chatbot, and the title and image from our own record in her language.
 */
export async function resolveSuggestedContents(
    raw: unknown,
    allowed: TAllowedContent[],
    lang: FlowLanguage,
): Promise<ISuggestedContent[]> {
    if (!Array.isArray(raw) || !raw.length || !allowed.length) return [];
    const allowedById = new Map(allowed.map((a) => [a.id, a]));

    const picked: TAllowedContent[] = [];
    let locked = 0;
    for (const item of raw) {
        const id = String((item as { id?: unknown })?.id ?? "");
        const entry = allowedById.get(id);
        if (!entry || picked.some((p) => p.id === id)) continue;
        if (entry.locked && locked >= MAX_LOCKED) continue;
        if (entry.locked) locked += 1;
        picked.push(entry);
        if (picked.length >= MAX_CARDS) break;
    }
    if (!picked.length) return [];

    const contents = await contentModel
        .find({ _id: { $in: picked.map((p) => p.id) } })
        .lean<IContent[]>();
    const byId = new Map(contents.map((c) => [String(c._id), c]));

    return picked.flatMap((p) => {
        const content = byId.get(p.id);
        if (!content) return [];
        const shown = localizeContent(content, lang);
        // BUG-030: the app plays the video right under the card. Her language's video
        // first, else the source's. A locked card gets no link: premium stays gated.
        const videoUrl = p.locked
            ? undefined
            : (contentVideoUrls(shown)[0] ?? contentVideoUrls(content)[0]);
        return [
            {
                contentId: p.id,
                title: shown.featuredTitle,
                featuredImage: shown.featuredImage,
                locked: p.locked,
                // From the source, not the localized copy: a video item stays a video.
                hasVideo: contentMediaType(content) !== EContentMediaType.ARTICLE,
                ...(videoUrl ? { videoUrl } : {}),
            },
        ];
    });
}
