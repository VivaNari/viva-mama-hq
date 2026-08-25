import { ESubscriptionTier, EUsageCounterKey } from "../../types/subscription.types";

/**
 * THE ENTITLEMENT MATRIX — the single source of truth for what each tier can do.
 *
 * This file is data, not logic. Everything that gates a feature reads from here, the
 * app renders its limits from here (via GET /subscription/me), and the matrix tests are
 * generated from here so config and tests cannot drift.
 *
 * Tuning the funnel — 2 unlocked products, a 150-char post cap, the AI daily cap —
 * must never require an app-store release, so no number below may be duplicated in the
 * client.
 */

export enum ECapability {
    AI_CHAT = "ai.chat",
    CHECKIN_WEEKLY = "checkin.weekly",
    CONTENT_GLOBAL_HEALTH = "content.globalHealth",
    CONTENT_WEEKLY_RECOVERY = "content.weeklyRecovery",
    CONTENT_OTHER = "content.other",
    PRODUCTS_VIEW = "products.view",
    COMMUNITY_READ = "community.read",
    COMMUNITY_POST = "community.post",
    MOOD_LOG = "moodLog",
    CONSULTATION_EXPERT = "consultation.expert",
    CONSULTATION_CARE_MANAGER = "consultation.careManager",
}

export enum EAccess {
    /** Feature is not available at this tier at all. */
    LOCKED = "LOCKED",
    ALLOWED = "ALLOWED",
}

export enum EQuotaWindow {
    /** Resets at midnight IST. */
    DAY = "DAY",
    /** One allowance for the whole subscription period (the trial's single check-in). */
    PERIOD = "PERIOD",
}

/** How a consultation is paid for at this tier. */
export enum EFulfilment {
    PAY_PER_SESSION = "PAY_PER_SESSION",
    CREDITS = "CREDITS",
}

export interface ICapabilityRule {
    access: EAccess;
    /**
     * Max uses per window, or null for unlimited. For content/products this is the
     * number of items unlocked rather than a rate.
     */
    limit?: number | null;
    window?: EQuotaWindow;
    /** Which usage_counters row backs `limit`. Only set for metered capabilities. */
    quotaKey?: EUsageCounterKey;
    /** Character cap for user-authored text. */
    maxChars?: number;
    fulfilment?: EFulfilment;
}

export type TEntitlementMatrix = Record<ESubscriptionTier, Record<ECapability, ICapabilityRule>>;

const UNLIMITED = { access: EAccess.ALLOWED, limit: null } as const;
const LOCKED = { access: EAccess.LOCKED } as const;

export const ENTITLEMENTS: TEntitlementMatrix = {
    [ESubscriptionTier.FREE]: {
        // PILOT: AI chat is unlimited on FREE. The daily cap (3 messages, metered by
        // EUsageCounterKey.AI_MESSAGE on a DAY window) was the top of the funnel, but the
        // pilot needs every user talking to Viva before it can judge what the paywall is
        // worth. Restoring it is this rule alone — the app reads the number from
        // GET /subscription/me, so no release is involved either way.
        [ECapability.AI_CHAT]: UNLIMITED,
        // The Viva Recovery Score is the core premium loop; giving it away free leaves
        // the paywall with little to sell.
        [ECapability.CHECKIN_WEEKLY]: LOCKED,
        [ECapability.CONTENT_GLOBAL_HEALTH]: UNLIMITED,
        // All recovery articles for the user's current week are open. The content-ops
        // paywall is structural: unclassified (null contentGroup) articles are filtered
        // All recovery articles for the user's current week are open.
        [ECapability.CONTENT_WEEKLY_RECOVERY]: UNLIMITED,
        // Unclassified articles act as the paywall teaser. FREE gets 0.
        [ECapability.CONTENT_OTHER]: LOCKED,
        [ECapability.PRODUCTS_VIEW]: { access: EAccess.ALLOWED, limit: 2 },
        [ECapability.COMMUNITY_READ]: UNLIMITED,
        [ECapability.COMMUNITY_POST]: { access: EAccess.ALLOWED, limit: null, maxChars: 150 },
        [ECapability.MOOD_LOG]: UNLIMITED,
        [ECapability.CONSULTATION_EXPERT]: {
            access: EAccess.ALLOWED,
            fulfilment: EFulfilment.PAY_PER_SESSION,
        },
        // Was LOCKED, which turned a non-paying user away entirely. Now the same
        // pay-per-session deal as an expert: no credit bucket at this tier, so the fee on
        // the counsellor's document is charged instead. The premium bucket keeps its
        // value because a credit still means not paying.
        [ECapability.CONSULTATION_CARE_MANAGER]: {
            access: EAccess.ALLOWED,
            fulfilment: EFulfilment.PAY_PER_SESSION,
        },
    },

    [ESubscriptionTier.TRIAL]: {
        [ECapability.AI_CHAT]: UNLIMITED,
        [ECapability.CHECKIN_WEEKLY]: {
            access: EAccess.ALLOWED,
            limit: 1,
            window: EQuotaWindow.PERIOD,
            quotaKey: EUsageCounterKey.CHECKIN_START,
        },
        [ECapability.CONTENT_GLOBAL_HEALTH]: UNLIMITED,
        [ECapability.CONTENT_WEEKLY_RECOVERY]: UNLIMITED,
        [ECapability.CONTENT_OTHER]: { access: EAccess.ALLOWED, limit: 5 },
        [ECapability.PRODUCTS_VIEW]: UNLIMITED,
        [ECapability.COMMUNITY_READ]: UNLIMITED,
        [ECapability.COMMUNITY_POST]: { access: EAccess.ALLOWED, limit: null, maxChars: 500 },
        [ECapability.MOOD_LOG]: UNLIMITED,
        // Settled requirement: the trial grants NO consultation credits. "Doctor
        // consultation as per the one time consultation" means the trial keeps the
        // existing pay-per-session flow, exactly as FREE.
        [ECapability.CONSULTATION_EXPERT]: {
            access: EAccess.ALLOWED,
            fulfilment: EFulfilment.PAY_PER_SESSION,
        },
        // The trial grants no consultation credits of either kind, so both consultation
        // types behave exactly as they do on FREE.
        [ECapability.CONSULTATION_CARE_MANAGER]: {
            access: EAccess.ALLOWED,
            fulfilment: EFulfilment.PAY_PER_SESSION,
        },
    },

    [ESubscriptionTier.PREMIUM]: {
        [ECapability.AI_CHAT]: UNLIMITED,
        [ECapability.CHECKIN_WEEKLY]: UNLIMITED,
        [ECapability.CONTENT_GLOBAL_HEALTH]: UNLIMITED,
        [ECapability.CONTENT_WEEKLY_RECOVERY]: UNLIMITED,
        [ECapability.CONTENT_OTHER]: UNLIMITED,
        [ECapability.PRODUCTS_VIEW]: UNLIMITED,
        [ECapability.COMMUNITY_READ]: UNLIMITED,
        [ECapability.COMMUNITY_POST]: { access: EAccess.ALLOWED, limit: null, maxChars: 500 },
        [ECapability.MOOD_LOG]: UNLIMITED,
        // Credits first, then fall back to paying per session once they run out.
        [ECapability.CONSULTATION_EXPERT]: {
            access: EAccess.ALLOWED,
            fulfilment: EFulfilment.CREDITS,
        },
        [ECapability.CONSULTATION_CARE_MANAGER]: {
            access: EAccess.ALLOWED,
            fulfilment: EFulfilment.CREDITS,
        },
    },
};

/** Trial length in days. */
export const TRIAL_DURATION_DAYS = 7;

export function getRule(tier: ESubscriptionTier, capability: ECapability): ICapabilityRule {
    return ENTITLEMENTS[tier][capability];
}
