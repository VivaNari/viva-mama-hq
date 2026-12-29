/**
 * BUG-029: Journey nudges. Birth confirmation on due date +0/+3/+7/+14 while the date is an
 * estimate; a check push when its window opens or 2 days before it closes; nothing for a
 * marked (done or missed) check, a stillbirth, or twice in one day.
 *
 * Run:  npx jest journeyNudges.test
 */
jest.mock(require.resolve("../src/config/firebase"), () => ({ __esModule: true, default: null }));
jest.mock(require.resolve("../src/config/redis.config"), () => ({ __esModule: true }));
const mockPush = jest.fn(async () => undefined);
jest.mock(require.resolve("../src/utils/sendPushNotification"), () => ({
    __esModule: true,
    sendPushNotification: (...args: unknown[]) => (mockPush as any)(...args),
}));

import { clearTestDb, closeTestDb, connectTestDb } from "./helpers/db";
import motherLogModel from "../src/models/mother-log.model";
import UserModel from "../src/models/user.model";
import { journeyNudgeFor, journeyNudges } from "../src/cron-jobs/journeyNudges";
import { EUserCategory } from "../src/types/user.types";

jest.setTimeout(120000);

const NOW = new Date("2027-01-15T06:00:00.000Z"); // 11:30 IST
const day = (n: number) => new Date(NOW.getTime() + n * 86_400_000);
const none = { anc: new Set<string>(), pnc: new Set<string>() };

const pregnantAtDay = (gestationalDay: number) => ({
    user_category: EUserCategory.NP,
    onboarding_data: { delivery_date: day(280 - gestationalDay), care_model: "public" },
});
const bornDaysAgo = (n: number, extra: Record<string, unknown> = {}) => ({
    user_category: EUserCategory.PP,
    onboarding_data: { delivery_date: day(-n), care_model: "public", delivery_outcome: "live_birth", ...extra },
});

describe("journeyNudgeFor", () => {
    it.each([0, 3, 7, 14])("asks to confirm the birth %i days after the due date", (n) => {
        const user = bornDaysAgo(n, { delivery_date_estimated: true });
        expect(journeyNudgeFor(user, none, NOW)).toEqual({ kind: "birth" });
    });

    it.each([1, 5, 10, 15])("no birth reminder on day %i", (n) => {
        const user = bornDaysAgo(n, { delivery_date_estimated: true });
        expect(journeyNudgeFor(user, none, NOW)?.kind).not.toBe("birth");
    });

    it("nudges a pregnancy check on the day its window opens", () => {
        // g1d: weeks 6–9 on the public ANC schedule; week 6 starts on gestational day 42.
        expect(journeyNudgeFor(pregnantAtDay(42), none, NOW)).toEqual({
            kind: "check",
            scheduleKind: "anc",
            itemId: "g1d",
        });
    });

    it("nudges a postnatal check 2 days before its window closes", () => {
        // n3a–n3e: days 36–56. Day 54 is two days before it closes.
        expect(journeyNudgeFor(bornDaysAgo(54), none, NOW)).toEqual({
            kind: "check",
            scheduleKind: "pnc",
            itemId: "n3a",
        });
    });

    it("skips checks she marked done or missed", () => {
        const marked = { anc: new Set<string>(), pnc: new Set(["n3a", "n3b", "n3c", "n3d", "n3e"]) };
        expect(journeyNudgeFor(bornDaysAgo(54), marked, NOW)).toBeNull();
    });

    it("says nothing on a day with no window opening or closing", () => {
        expect(journeyNudgeFor(bornDaysAgo(45), none, NOW)).toBeNull();
    });

    it("says nothing after a stillbirth", () => {
        expect(journeyNudgeFor(bornDaysAgo(0, { delivery_outcome: "still_birth" }), none, NOW)).toBeNull();
    });

    it("treats her as postpartum from the due date after 14 days unconfirmed", () => {
        // 36 days past an estimated due date: the PNC 6-week window (days 36–56) opens.
        const user = bornDaysAgo(36, { delivery_date_estimated: true });
        expect(journeyNudgeFor(user, none, NOW)).toEqual({ kind: "check", scheduleKind: "pnc", itemId: "n3a" });
    });
});

describe("journeyNudges job", () => {
    beforeAll(connectTestDb);
    afterEach(async () => {
        await clearTestDb();
        mockPush.mockClear();
    });
    afterAll(closeTestDb);

    const makeUser = (fields: Record<string, unknown>) =>
        UserModel.create({
            mobile_number: `9${Math.floor(100000000 + Math.random() * 899999999)}`,
            FCM_token: "token",
            ...fields,
        } as any);

    it("sends one push and not again the same day", async () => {
        const user = await makeUser(bornDaysAgo(3, { delivery_date_estimated: true }));
        expect((await journeyNudges(NOW)).sent).toBe(1);
        expect(mockPush).toHaveBeenCalledWith(
            expect.objectContaining({ data: { type: "JOURNEY_BIRTH" }, title: "Has your baby arrived?" }),
        );
        expect((await UserModel.findById(user._id).lean())?.journey_nudged_at).toBeTruthy();
        expect((await journeyNudges(new Date(NOW.getTime() + 60_000))).sent).toBe(0);
    });

    it("leaves out a check she marked missed", async () => {
        const user = await makeUser(bornDaysAgo(54));
        for (const itemId of ["n3a", "n3b", "n3c", "n3d", "n3e"]) {
            await motherLogModel.create({
                userId: user._id,
                logType: "pnc_schedule_item",
                fields: { itemId, missed: true },
                loggedAt: NOW,
                logDate: NOW,
                source: "manual",
            } as any);
        }
        expect((await journeyNudges(NOW)).sent).toBe(0);
    });
});
