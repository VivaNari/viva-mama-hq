/**
 * BUG-023: her health history, filled in later from the profile instead of at sign-up.
 *
 * One source of truth for which history questions apply to her and which are still
 * empty. The reminder cron, the profile card and the chatbot's "Add your health details"
 * button all read it. The rules match onboarding: NN_WOMEN_INDICATORS and
 * isOnboardingNodeUnlocked in constants/chat.ts, and the profile's HIDDEN_FOR_NOT_PREGNANT.
 *
 * Weight is not here: it lives in her weight log, not in onboarding_data. ABHA is not
 * either: it is optional, and the profile only takes the number.
 */
import { EUserCategory, IUser } from "../../types/user.types";

export const HISTORY_GROUPS = [
    "medical",
    "pregnancy",
    "delivery",
    "habits",
    "support",
] as const;
export type THistoryGroup = (typeof HISTORY_GROUPS)[number];

export interface IHealthHistoryStatus {
    complete: boolean;
    /** Groups that apply to her, in profile order. */
    groups: THistoryGroup[];
    /** Groups with at least one unanswered question. */
    missingGroups: THistoryGroup[];
}

type TData = Record<string, unknown> | null | undefined;

const answered = (value: unknown): boolean =>
    Array.isArray(value) ? value.length > 0 : value !== null && value !== undefined && value !== "";

/** onboarding_data fields per group that apply to her. */
function fieldsFor(group: THistoryGroup, category: string | undefined, data: TData): string[] {
    const notPregnant = category === EUserCategory.NN;
    const postpartum = category === EUserCategory.PP;
    switch (group) {
        case "medical":
            return [
                "past_medications",
                "current_medications",
                "height_cm",
                "care_model",
                ...(notPregnant ? [] : ["health_history", "care_facility"]),
            ];
        case "pregnancy":
            if (notPregnant) return [];
            return [
                "conception_method",
                "pregnancy_conditions",
                "parity",
                ...(data?.parity === "multiparous"
                    ? ["pregnancies_count", "living_children_count"]
                    : []),
            ];
        case "delivery":
            if (!postpartum) return [];
            // No feeding question after a stillbirth.
            return data?.delivery_outcome === "still_birth"
                ? ["delivery_type"]
                : ["delivery_type", "feeding_method"];
        case "habits":
            return ["tobacco_use", "alcohol_use"];
        case "support":
            return notPregnant ? [] : ["social_support"];
    }
}

export function healthHistoryStatus(
    user: Pick<IUser, "user_category" | "onboarding_data"> | null | undefined,
): IHealthHistoryStatus {
    const category = user?.user_category as string | undefined;
    const data = user?.onboarding_data as unknown as TData;
    const groups: THistoryGroup[] = [];
    const missingGroups: THistoryGroup[] = [];
    for (const group of HISTORY_GROUPS) {
        const fields = fieldsFor(group, category, data);
        if (!fields.length) continue;
        groups.push(group);
        if (fields.some((f) => !answered(data?.[f]))) missingGroups.push(group);
    }
    return { complete: missingGroups.length === 0, groups, missingGroups };
}
