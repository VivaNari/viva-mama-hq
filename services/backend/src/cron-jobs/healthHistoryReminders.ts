/**
 * BUG-023: remind mothers to fill their health history from the profile.
 *
 * Sign-up asks only the basics (BUG-022); the rest is her health history. A mother with
 * any part still empty gets a push on day 1, 3, 7, 21 and 35 after she finished sign-up
 * (or after the job first saw her, for older accounts), at most 5 in all, and none once it is complete. Daily at 11:00 IST.
 */
import { getHealthHistoryNotification } from "../constants/chat";
import UserModel from "../models/user.model";
import { healthHistoryStatus } from "../services/users/health-history";
import { resolveLanguage } from "../utils/i18n/localizeFlowDefinition";
import logger, { createModuleLogger } from "../utils/logger";
import { sendPushNotification } from "../utils/sendPushNotification";

const log = createModuleLogger(logger, "healthHistoryReminders");

const MS_PER_DAY = 1000 * 60 * 60 * 24;
/** Days after the job first sees her, one per reminder. */
export const REMINDER_DAYS = [1, 3, 7, 21, 35] as const;

export interface IHealthHistoryRemindersResult {
    scanned: number;
    started: number;
    sent: number;
    errors: number;
}

/** Whether reminder number `count` (0-based) is due on `now`. */
export function reminderDue(
    startedAt: Date,
    count: number,
    lastSentAt: Date | null | undefined,
    now: Date,
): boolean {
    const dueDay = REMINDER_DAYS[count];
    if (dueDay === undefined) return false;
    const days = (now.getTime() - startedAt.getTime()) / MS_PER_DAY;
    if (days < dueDay) return false;
    // Never two in one day, even if the job runs twice.
    return !lastSentAt || now.getTime() - lastSentAt.getTime() >= MS_PER_DAY / 2;
}

export const healthHistoryReminders = async (
    now: Date = new Date(),
): Promise<IHealthHistoryRemindersResult> => {
    const result: IHealthHistoryRemindersResult = { scanned: 0, started: 0, sent: 0, errors: 0 };
    try {
        const cursor = UserModel.find({
            "is_onboarded.is_questionnaire_completed": true,
            "history_reminders.count": { $not: { $gte: REMINDER_DAYS.length } },
        })
            .select("user_category onboarding_data FCM_token preferred_language history_reminders")
            .lean()
            .cursor();

        for await (const user of cursor as any) {
            result.scanned += 1;
            try {
                if (healthHistoryStatus(user).complete) continue;

                const state = user.history_reminders ?? {};
                // Counted from when she finished sign-up, else from when the job first saw her.
                const startedAt = state.started_at ?? user.onboarding_data?.onboarded_at ?? null;
                if (!startedAt) {
                    await UserModel.updateOne(
                        { _id: user._id },
                        { $set: { "history_reminders.started_at": now, "history_reminders.count": 0 } },
                    );
                    result.started += 1;
                    continue;
                }
                const count = state.count ?? 0;
                if (!reminderDue(new Date(startedAt), count, state.last_sent_at, now)) continue;
                if (!user.FCM_token) continue;

                const copy = getHealthHistoryNotification(resolveLanguage(user.preferred_language));
                await sendPushNotification({
                    token: user.FCM_token,
                    title: copy.title,
                    body: copy.body,
                    data: { type: "HEALTH_HISTORY" },
                });
                await UserModel.updateOne(
                    { _id: user._id },
                    { $set: { "history_reminders.count": count + 1, "history_reminders.last_sent_at": now } },
                );
                result.sent += 1;
            } catch (error: any) {
                result.errors += 1;
                log.error({ error: error?.message, userId: user._id }, "Health history reminder failed");
            }
        }
    } catch (error: any) {
        result.errors += 1;
        log.error({ error: error?.message }, "Health history reminders job failed");
    }
    log.info(result, "Health history reminders done");
    return result;
};
