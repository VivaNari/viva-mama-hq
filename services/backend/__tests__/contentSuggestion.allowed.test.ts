jest.mock(require.resolve("../src/config/firebase"), () => ({ __esModule: true, default: null }));

import contentModel from "../src/models/content.model";
import profileModel from "../src/models/content-search-profile.model";
import {
    allowedSuggestionContents,
    resolveSuggestedContents,
} from "../src/services/contents/content-suggestion.service";
import { contentSourceHash } from "../src/services/contents/content-source";
import { EContentGroup } from "../src/types/content.types";
import { EUserCategory, IUser } from "../src/types";
import { FlowLanguageEnum } from "../src/types/chat.types";
import { ESubscriptionTier } from "../src/types/subscription.types";
import { connectTestDb, closeTestDb, clearTestDb } from "./helpers/db";

const DAY = 24 * 60 * 60 * 1000;

function user(over: Partial<IUser> = {}): IUser {
    return {
        _id: "6aa13adc1fe83588ef0538d4",
        user_category: EUserCategory.PP,
        current_weekdays: { weeks: 4, days: 0 },
        ...over,
    } as unknown as IUser;
}

const premium = () =>
    user({
        subscription: {
            tier: ESubscriptionTier.PREMIUM,
            currentPeriodEnd: new Date(Date.now() + 30 * DAY),
        },
    } as Partial<IUser>);

async function content(title: string, over: Record<string, unknown> = {}) {
    return contentModel.create({
        featuredImage: "i",
        featuredTitle: title,
        category: ["PP", "NP"],
        validWeekStart: 1,
        validWeekEnd: 52,
        contentBody: [{ contentType: "PARAGRAPH", body: `${title} body.` }],
        ...over,
    });
}

async function profile(
    doc: Awaited<ReturnType<typeof content>>,
    over: Record<string, unknown> = {},
) {
    return profileModel.create({
        contentId: doc._id,
        status: "APPROVED",
        summary: "s",
        oneLiner: "o",
        suitableFor: ["PP"],
        sourceHash: contentSourceHash(doc),
        revision: 1,
        ...over,
    });
}

const ids = (list: { id: string }[]) => list.map((c) => c.id).sort();

describe("allowedSuggestionContents", () => {
    beforeAll(connectTestDb);
    afterAll(closeTestDb);
    afterEach(clearTestDb);

    it("only approved, unchanged profiles that suit her stage", async () => {
        const ok = await content("Ok", { contentGroup: EContentGroup.GLOBAL_HEALTH });
        const draft = await content("Draft", { contentGroup: EContentGroup.GLOBAL_HEALTH });
        const none = await content("No profile", { contentGroup: EContentGroup.GLOBAL_HEALTH });
        const edited = await content("Edited", { contentGroup: EContentGroup.GLOBAL_HEALTH });
        const pregnant = await content("Pregnant", { contentGroup: EContentGroup.GLOBAL_HEALTH });
        await profile(ok);
        await profile(draft, { status: "DRAFT" });
        await profile(edited);
        await contentModel.updateOne({ _id: edited._id }, { featuredTitle: "Edited later" });
        await profile(pregnant, { suitableFor: ["NP"] });
        void none;

        expect(ids(await allowedSuggestionContents(user()))).toEqual([String(ok._id)]);
    });

    it("follows the app's visibility: stage category and week", async () => {
        const otherStage = await content("NN only", { category: ["NN"] });
        const laterWeek = await content("Week 10+", { validWeekStart: 10 });
        await profile(otherStage);
        await profile(laterWeek);
        expect(await allowedSuggestionContents(user())).toEqual([]);
        expect(
            ids(
                await allowedSuggestionContents(
                    user({ current_weekdays: { weeks: 12 } } as Partial<IUser>),
                ),
            ),
        ).toEqual([String(laterWeek._id)]);
    });

    it("marks items past her tier's slice as locked, as the content list does", async () => {
        // Unclassified articles are the paywall: FREE gets none, PREMIUM all.
        const free = await content("Global", { contentGroup: EContentGroup.GLOBAL_HEALTH });
        const paid = await content("Unclassified");
        await profile(free);
        await profile(paid);

        const forFree = await allowedSuggestionContents(user());
        expect(forFree).toEqual(
            expect.arrayContaining([
                { id: String(free._id), locked: false },
                { id: String(paid._id), locked: true },
            ]),
        );
        const forPremium = await allowedSuggestionContents(premium());
        expect(forPremium.every((c) => !c.locked)).toBe(true);
    });

    it("nothing for a user without a stage or week", async () => {
        const ok = await content("Ok", { contentGroup: EContentGroup.GLOBAL_HEALTH });
        await profile(ok);
        expect(
            await allowedSuggestionContents(user({ user_category: undefined } as Partial<IUser>)),
        ).toEqual([]);
        expect(
            await allowedSuggestionContents(
                user({ current_weekdays: undefined } as Partial<IUser>),
            ),
        ).toEqual([]);
    });
});

describe("resolveSuggestedContents", () => {
    beforeAll(connectTestDb);
    afterAll(closeTestDb);
    afterEach(clearTestDb);

    const EN = FlowLanguageEnum.EN;

    it("keeps only allowed picks, with our title and image and the server's lock", async () => {
        const a = await content("Stitches", {
            contentBody: [{ contentType: "VIDEO", body: "https://youtu.be/x" }],
        });
        const b = await content("Milk");
        const outside = await content("Not allowed");
        const allowed = [
            { id: String(a._id), locked: true },
            { id: String(b._id), locked: false },
        ];
        const cards = await resolveSuggestedContents(
            [
                // The chatbot's lock flag is ignored; ours wins.
                { id: String(a._id), locked: false },
                { id: String(outside._id) },
                { id: String(b._id) },
            ],
            allowed,
            EN,
        );
        expect(cards).toEqual([
            {
                contentId: String(a._id),
                title: "Stitches",
                featuredImage: "i",
                locked: true,
                hasVideo: true,
            },
            {
                contentId: String(b._id),
                title: "Milk",
                featuredImage: "i",
                locked: false,
                hasVideo: false,
            },
        ]);
    });

    it("an unlocked video card carries its video link (BUG-030)", async () => {
        const v = await content("Bathing your baby", {
            contentBody: [
                { contentType: "PARAGRAPH", body: "How to bathe." },
                { contentType: "VIDEO", body: "https://youtu.be/abcdefghijk" },
            ],
        });
        const cards = await resolveSuggestedContents(
            [{ id: String(v._id) }],
            [{ id: String(v._id), locked: false }],
            EN,
        );
        expect(cards[0]).toMatchObject({ hasVideo: true, videoUrl: "https://youtu.be/abcdefghijk" });
    });

    it("at most two cards and one locked, without duplicates", async () => {
        const docs = await Promise.all(["A", "B", "C", "D"].map((t) => content(t)));
        const allowed = docs.map((d, i) => ({ id: String(d._id), locked: i < 2 }));
        const cards = await resolveSuggestedContents(
            [docs[0], docs[0], docs[1], docs[2], docs[3]].map((d) => ({ id: String(d._id) })),
            allowed,
            EN,
        );
        expect(cards.map((c) => c.title)).toEqual(["A", "C"]);
    });

    it("nothing for junk input", async () => {
        expect(await resolveSuggestedContents(null, [], EN)).toEqual([]);
        expect(
            await resolveSuggestedContents(
                [{ id: { $ne: null } }],
                [{ id: "x", locked: false }],
                EN,
            ),
        ).toEqual([]);
    });
});
