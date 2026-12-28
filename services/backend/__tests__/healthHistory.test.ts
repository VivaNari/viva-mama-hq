/**
 * BUG-023: her health history status and the reminders to fill it.
 */
jest.mock(require.resolve("../src/config/firebase"), () => ({ __esModule: true, default: null }));
jest.mock(require.resolve("../src/config/redis.config"), () => ({ __esModule: true }));
const mockPush = jest.fn(async () => undefined);
jest.mock(require.resolve("../src/utils/sendPushNotification"), () => ({
    __esModule: true,
    sendPushNotification: (...args: unknown[]) => (mockPush as any)(...args),
}));

import { clearTestDb, closeTestDb, connectTestDb } from "./helpers/db";
import UserModel from "../src/models/user.model";
import { healthHistoryReminders, reminderDue } from "../src/cron-jobs/healthHistoryReminders";
import { healthHistoryStatus } from "../src/services/users/health-history";
import { EUserCategory } from "../src/types/user.types";

const DAY = 24 * 60 * 60 * 1000;

const FULL = {
    past_medications: ["history_none"],
    current_medications: ["meds_none"],
    height_cm: 160,
    care_model: "public",
    abha_status: "no",
    health_history: ["history_conditions_none"],
    care_facility: "AIIMS",
    conception_method: "natural",
    pregnancy_conditions: ["none"],
    parity: "first_time",
    delivery_type: "vaginal",
    feeding_method: "only_breastmilk",
    tobacco_use: "never",
    alcohol_use: "never",
    social_support: "family_help",
};

describe("healthHistoryStatus", () => {
    it("is complete when everything that applies is answered", () => {
        const s = healthHistoryStatus({ user_category: EUserCategory.PP, onboarding_data: FULL } as any);
        expect(s).toEqual({
            complete: true,
            groups: ["medical", "pregnancy", "delivery", "habits", "support"],
            missingGroups: [],
        });
    });

    it("lists the groups with something empty", () => {
        const s = healthHistoryStatus({
            user_category: EUserCategory.PP,
            onboarding_data: { ...FULL, tobacco_use: null, pregnancy_conditions: [] },
        } as any);
        expect(s.missingGroups).toEqual(["pregnancy", "habits"]);
    });

    it("a pregnant mother has no delivery group; earlier pregnancies only if not her first", () => {
        const s = healthHistoryStatus({
            user_category: EUserCategory.NP,
            onboarding_data: { ...FULL, delivery_type: null, parity: "multiparous" },
        } as any);
        expect(s.groups).not.toContain("delivery");
        expect(s.missingGroups).toEqual(["pregnancy"]);
    });

    it("a woman who is not pregnant only has medical and habits", () => {
        const s = healthHistoryStatus({ user_category: EUserCategory.NN, onboarding_data: {} } as any);
        expect(s.groups).toEqual(["medical", "habits"]);
        expect(s.complete).toBe(false);
    });

    it("no feeding question after a stillbirth", () => {
        const s = healthHistoryStatus({
            user_category: EUserCategory.PP,
            onboarding_data: { ...FULL, delivery_outcome: "still_birth", feeding_method: null },
        } as any);
        expect(s.complete).toBe(true);
    });
});

describe("reminderDue", () => {
    const start = new Date("2026-12-01T05:30:00Z");
    it("follows day 1, 3, 7, 21, 35 and stops after 5", () => {
        expect(reminderDue(start, 0, null, new Date(start.getTime() + 0.5 * DAY))).toBe(false);
        expect(reminderDue(start, 0, null, new Date(start.getTime() + 1 * DAY))).toBe(true);
        expect(reminderDue(start, 1, null, new Date(start.getTime() + 2 * DAY))).toBe(false);
        expect(reminderDue(start, 3, null, new Date(start.getTime() + 21 * DAY))).toBe(true);
        expect(reminderDue(start, 5, null, new Date(start.getTime() + 90 * DAY))).toBe(false);
    });
    it("never twice in one day", () => {
        const now = new Date(start.getTime() + 3 * DAY);
        expect(reminderDue(start, 1, new Date(now.getTime() - 60 * 1000), now)).toBe(false);
    });
});

describe("healthHistoryReminders job", () => {
    beforeAll(connectTestDb);
    afterAll(closeTestDb);
    afterEach(async () => {
        await clearTestDb();
        mockPush.mockClear();
    });

    const user = (over: Record<string, unknown>) =>
        UserModel.create({
            user_category: EUserCategory.NN,
            FCM_token: "tok",
            preferred_language: "en",
            is_onboarded: { is_questionnaire_completed: true },
            ...over,
        } as any);

    it("reminds an incomplete mother on day 1, then waits for day 3", async () => {
        const onboarded = new Date("2026-12-01T05:30:00Z");
        const u = await user({ onboarding_data: { onboarded_at: onboarded } });

        await healthHistoryReminders(new Date(onboarded.getTime() + 1.2 * DAY));
        await healthHistoryReminders(new Date(onboarded.getTime() + 2 * DAY));

        expect(mockPush).toHaveBeenCalledTimes(1);
        expect((mockPush.mock.calls[0] as any)[0].data).toEqual({ type: "HEALTH_HISTORY" });
        const saved = await UserModel.findById(u._id).lean();
        expect(saved!.history_reminders!.count).toBe(1);
    });

    it("does not remind a mother whose history is complete", async () => {
        await user({
            onboarding_data: {
                onboarded_at: new Date("2026-12-01"),
                past_medications: ["history_none"],
                current_medications: ["meds_none"],
                height_cm: 160,
                care_model: "public",
                abha_status: "no",
                tobacco_use: "never",
                alcohol_use: "never",
            },
        });
        await healthHistoryReminders(new Date("2026-12-10"));
        expect(mockPush).not.toHaveBeenCalled();
    });

    it("starts counting for an older account with no sign-up date", async () => {
        const u = await user({ onboarding_data: {} });
        const res = await healthHistoryReminders(new Date("2026-12-10T05:30:00Z"));
        expect(res.started).toBe(1);
        expect(mockPush).not.toHaveBeenCalled();
        const saved = await UserModel.findById(u._id).lean();
        expect(saved!.history_reminders!.started_at).toBeTruthy();
    });
});
