import { DEFAULT_FLOW_LANGUAGE, FlowLanguage } from "../types/chat.types";

export const NAME_QUERY = "Please provide a valid name so that we can proceed.";
// ============================================
// Flow Configuration
// ============================================

export const WEEKLY_CHECKIN_SLUG = "weekly-checkin-v1";

export const WEEKLY_CHECKIN_FLOW_TYPE = "CHECK_IN";

// ============================================
// Timing Configuration
// ============================================

export const CHECKIN_EXPIRY_DAYS = 7; // Days after which uncompleted check-in expires
export const MAX_RETROACTIVE_WEEKS = 40; // Can complete check-ins up to 4 weeks old

export const CHECKIN_REMINDER_INTERVALS = [1, 3, 5]; // Days after trigger to send reminders

// ============================================
// Node Elimination Configuration
// ============================================

export const ELIMINATION_INDICATORS = [
    "Lochia / Bleeding",
    "Perineal/C-section Wound",
    "Mobility/Movement",
    "Constipation",
];

export const BREASTFEEDING_DEPENDENT_INDICATORS = ["Lactation Status", "Supplement Adherence"];

export const NP_WOMEN_INDICATORS = ["Delivery Type", "Delivery Outcome"];
export const NN_WOMEN_INDICATORS = [
    "Conception Method",
    "Pregnancy Conditions",
    "Delivery Type",
    "Delivery Outcome",
    "Social Support",
    "Parity",
];

export const STOPPED_BREASTFEEDING_SCORE = -1;

// ============================================
// Messages
// ============================================

export const WEEKLY_CHECKIN_MESSAGES = {
    THANK_YOU:
        "Thank you for completing your check-in! Your score is being generated. Please check the dashboard.",
    ALREADY_COMPLETED: "You have already completed the check-in for this week.",
    NOT_TRIGGERED: "Weekly check-in has not been triggered for this week yet.",
    EXPIRED: "This weekly check-in has expired.",
    FLOW_NOT_FOUND: "Weekly check-in flow not found.",
    INVALID_WEEK: "Invalid week specified for check-in.",
    RECONNECTED: "Reconnected to existing check-in session.",
} as const;

// ============================================
// Notification Templates
// ============================================

interface NotificationCopy {
    title: string;
    body: string;
}

type CheckinNotificationKey = "NEW_CHECKIN" | "REMINDER" | "COMPLETED";

/**
 * Localized weekly check-in push-notification copy, keyed by language code.
 * Add a new language by adding a bundle; missing languages/keys fall back to
 * English via `getCheckinNotification`.
 */
export const WEEKLY_CHECKIN_NOTIFICATIONS_I18N: Record<
    FlowLanguage,
    Record<CheckinNotificationKey, NotificationCopy>
> = {
    en: {
        NEW_CHECKIN: {
            title: "Weekly Check-in Available",
            body: "Your weekly health check-in is ready. Take a few minutes to track your progress.",
        },
        REMINDER: {
            title: "Complete Your Check-in",
            body: "Don't forget to complete your weekly health check-in.",
        },
        COMPLETED: {
            title: "Check-in Complete",
            body: "Great job! Your weekly check-in has been submitted.",
        },
    },
    hi: {
        NEW_CHECKIN: {
            title: "साप्ताहिक जाँच उपलब्ध है",
            body: "आपकी साप्ताहिक स्वास्थ्य जाँच तैयार है। अपनी प्रगति ट्रैक करने के लिए कुछ मिनट निकालें।",
        },
        REMINDER: {
            title: "अपनी जाँच पूरी करें",
            body: "अपनी साप्ताहिक स्वास्थ्य जाँच पूरी करना न भूलें।",
        },
        COMPLETED: {
            title: "जाँच पूरी हुई",
            body: "बहुत बढ़िया! आपकी साप्ताहिक जाँच जमा हो गई है।",
        },
    },
};

/**
 * Resolve a weekly check-in notification's copy for the given language,
 * falling back to English when the language or key is unavailable.
 */
export const getCheckinNotification = (
    key: CheckinNotificationKey,
    lang: FlowLanguage = DEFAULT_FLOW_LANGUAGE,
): NotificationCopy => {
    const bundle = WEEKLY_CHECKIN_NOTIFICATIONS_I18N[lang] ?? WEEKLY_CHECKIN_NOTIFICATIONS_I18N.en;
    return bundle[key] ?? WEEKLY_CHECKIN_NOTIFICATIONS_I18N.en[key];
};

// Backward-compatible English alias.
export const WEEKLY_CHECKIN_NOTIFICATIONS = WEEKLY_CHECKIN_NOTIFICATIONS_I18N.en;

// ============================================
// SSE Event Types
// ============================================

export const CHECKIN_SSE_EVENTS = {
    QUESTION: "checkin_question",
    END_FLOW: "end_flow",
    ERROR: "error",
    RECONNECT: "reconnect",
} as const;

// Backward-compatible English alias; prefer getCheckinNotification("REMINDER", lang).
export const REMINDER_NOTIFICATION = WEEKLY_CHECKIN_NOTIFICATIONS_I18N.en.REMINDER;
