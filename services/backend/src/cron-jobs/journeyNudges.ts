/**
 * BUG-029: nudge mothers to keep their Journey up to date. Daily at 10:00 IST, at most one
 * Journey push a day, first match wins:
 *
 *   1. Birth not confirmed: her due date passed 0, 3, 7 or 14 days ago and the birth date
 *      is still the estimate. After 14 days the app moves her Journey on by itself.
 *   2. A check on her care schedule (ANC in pregnancy, PNC after birth) opens today, or
 *      closes in 2 days, and she has not marked it done or missed.
 *
 * Her place on the schedule is worked out as the app's journeyPosition does.
 */
import { CARE_SCHEDULES, CareKind, CareScheduleItem } from "@vivamama/care-schedules";

import { getJourneyNotification } from "../constants/chat";
import motherLogModel from "../models/mother-log.model";
import UserModel from "../models/user.model";
import { EUserCategory } from "../types/user.types";
import { resolveLanguage } from "../utils/i18n/localizeFlowDefinition";
import { istCalendarDaysBetween } from "../utils/functions/postpartumWeek";
import logger, { createModuleLogger } from "../utils/logger";
import { sendPushNotification } from "../utils/sendPushNotification";

const log = createModuleLogger(logger, "journeyNudges");

const MS_PER_DAY = 1000 * 60 * 60 * 24;
const FULL_TERM_DAYS = 280;
/** Days after the due date when an unconfirmed birth gets a reminder. */
export const BIRTH_REMINDER_DAYS = [0, 3, 7, 14] as const;
/** After this many days past the due date the app treats her as postpartum from it. */
export const AWAITING_BIRTH_DAYS = 14;
/** The second nudge for a check: this many days before its window closes. */
const CLOSING_SOON_DAYS = 2;
const LABOUR_WINDOW_DAYS = 3;

export type JourneyNudge = { kind: "birth" } | { kind: "check"; scheduleKind: CareKind; itemId: string };

export interface IJourneyNudgesResult {
    scanned: number;
    sent: number;
    errors: number;
}

interface NudgeUser {
    user_category?: string | null;
    onboarding_data?: Record<string, any> | null;
}

/** Where she is on a care schedule: ANC by gestational day, PNC by day since birth. */
export const schedulePlace = (
    user: NudgeUser,
    now: Date,
): { kind: CareKind; day: number } | null => {
    const data = user.onboarding_data ?? {};
    if (!data.delivery_date) return null;
    const sinceDate = istCalendarDaysBetween(new Date(data.delivery_date), now);
    if (user.user_category === EUserCategory.NP) {
        return { kind: "anc", day: FULL_TERM_DAYS + sinceDate };
    }
    if (user.user_category !== EUserCategory.PP) return null;
    if (data.delivery_date_estimated) {
        // Awaiting the birth: pregnant until 14 days past the due date, then postpartum from it.
        return sinceDate > AWAITING_BIRTH_DAYS
            ? { kind: "pnc", day: sinceDate }
            : { kind: "anc", day: FULL_TERM_DAYS + Math.max(sinceDate, 0) };
    }
    return sinceDate >= 0 ? { kind: "pnc", day: sinceDate } : null;
};

/** The item's window in days on her schedule (ANC weeks are whole weeks). */
const windowDays = (kind: CareKind, item: CareScheduleItem): { open: number; close: number } =>
    kind === "anc"
        ? { open: item.start * 7, close: item.end * 7 + 6 }
        : { open: item.start, close: item.end };

/** The same filter as the app's scheduleFor: only items that apply to her. */
const applies = (item: CareScheduleItem, data: Record<string, any>): boolean => {
    if (item.ongoing) return false;
    if (item.liveBirthOnly && data.delivery_outcome === "still_birth") return false;
    if (item.condition === "caesarean") return data.delivery_type === "c_section";
    if (item.condition === "gdm") {
        return (
            (data.pregnancy_conditions ?? []).includes("gestational_diabetes") ||
            (data.health_history ?? []).includes("prior_gdm")
        );
    }
    return true;
};

/** What to nudge her about today, if anything. `marked` = item ids done or missed. */
export const journeyNudgeFor = (
    user: NudgeUser,
    marked: { anc: ReadonlySet<string>; pnc: ReadonlySet<string> },
    now: Date,
): JourneyNudge | null => {
    const data = user.onboarding_data ?? {};
    if (data.delivery_outcome === "still_birth") return null;
    if (!data.delivery_date) return null;

    const sinceDate = istCalendarDaysBetween(new Date(data.delivery_date), now);
    if (
        user.user_category === EUserCategory.PP &&
        data.delivery_date_estimated &&
        (BIRTH_REMINDER_DAYS as readonly number[]).includes(sinceDate)
    ) {
        return { kind: "birth" };
    }

    const labour = data.labour_started_at ? new Date(data.labour_started_at) : null;
    if (labour && istCalendarDaysBetween(labour, now) <= LABOUR_WINDOW_DAYS) return null;

    const place = schedulePlace(user, now);
    if (!place) return null;
    const route = data.care_model === "private" ? "private" : "public";
    const items = CARE_SCHEDULES[place.kind][route].groups.flatMap((group) => group.items);
    for (const item of items) {
        if (marked[place.kind].has(item.id) || !applies(item, data)) continue;
        const { open, close } = windowDays(place.kind, item);
        const closingSoon = close - open > CLOSING_SOON_DAYS && place.day === close - CLOSING_SOON_DAYS;
        if (place.day === open || closingSoon) {
            return { kind: "check", scheduleKind: place.kind, itemId: item.id };
        }
    }
    return null;
};

const markedItems = async (userId: unknown) => {
    const ticks = await motherLogModel
        .find({ userId, logType: { $in: ["anc_schedule_item", "pnc_schedule_item"] } })
        .select("logType fields.itemId")
        .lean();
    const marked = { anc: new Set<string>(), pnc: new Set<string>() };
    for (const tick of ticks as any[]) {
        (tick.logType === "anc_schedule_item" ? marked.anc : marked.pnc).add(tick.fields?.itemId);
    }
    return marked;
};

export const journeyNudges = async (now: Date = new Date()): Promise<IJourneyNudgesResult> => {
    const result: IJourneyNudgesResult = { scanned: 0, sent: 0, errors: 0 };
    try {
        const cursor = UserModel.find({
            user_category: { $in: [EUserCategory.NP, EUserCategory.PP] },
            FCM_token: { $exists: true, $ne: null },
            "onboarding_data.delivery_date": { $ne: null },
        })
            .select("user_category onboarding_data FCM_token preferred_language journey_nudged_at")
            .lean()
            .cursor();

        for await (const user of cursor as any) {
            result.scanned += 1;
            try {
                // Never two in one day, even if the job runs twice.
                const last = user.journey_nudged_at ? new Date(user.journey_nudged_at) : null;
                if (last && now.getTime() - last.getTime() < MS_PER_DAY / 2) continue;

                const nudge = journeyNudgeFor(user, await markedItems(user._id), now);
                if (!nudge) continue;

                const copy = getJourneyNotification(nudge.kind, resolveLanguage(user.preferred_language));
                await sendPushNotification({
                    token: user.FCM_token,
                    title: copy.title,
                    body: copy.body,
                    data:
                        nudge.kind === "birth"
                            ? { type: "JOURNEY_BIRTH" }
                            : { type: "JOURNEY_CHECK", kind: nudge.scheduleKind, itemId: nudge.itemId },
                });
                await UserModel.updateOne({ _id: user._id }, { $set: { journey_nudged_at: now } });
                result.sent += 1;
            } catch (error: any) {
                result.errors += 1;
                log.error({ error: error?.message, userId: user._id }, "Journey nudge failed");
            }
        }
    } catch (error: any) {
        result.errors += 1;
        log.error({ error: error?.message }, "Journey nudges job failed");
    }
    log.info(result, "Journey nudges done");
    return result;
};
