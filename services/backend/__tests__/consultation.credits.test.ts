jest.mock(require.resolve("../src/config/firebase"), () => ({ __esModule: true, default: null }));
jest.mock(require.resolve("../src/config/redis.config"), () => ({ __esModule: true }));
jest.mock("razorpay", () =>
    jest.fn().mockImplementation(() => ({ orders: { create: jest.fn() } })),
);
jest.mock(require.resolve("../src/utils/sendPushNotification"), () => ({
    __esModule: true,
    sendPushNotification: jest.fn(async () => undefined),
}));
jest.mock(
    require.resolve("../src/services/getgabs/sendWhatsappMessageForConsultationBooking"),
    () => ({
        __esModule: true,
        EConsultationBookingTemplate: {
            EXPERT: "expert_consultation_booking_v2",
            CARE_MANAGER: "care_manager_callback_v2",
        },
        sendWhatsappMessageForConsultationBooking: jest.fn(async () => undefined),
    }),
);
// Booking now mints a Meet room before notifying. Stubbed to null — the "Meet is off or
// unreachable" path — so these tests keep asserting credit behaviour and never reach out
// to Google.
jest.mock(require.resolve("../src/services/google-meet/meet-space.service"), () => ({
    __esModule: true,
    meetSpaceService: { createMeetSpace: jest.fn(async () => null) },
}));

import { connectTestDb, closeTestDb, clearTestDb } from "./helpers/db";
import UserModel from "../src/models/user.model";
import consultationModel from "../src/models/consultation.model";
import consultationCreditModel from "../src/models/consultation-credit.model";
import careManagerModel from "../src/models/care-manager.model";
import subscriptionModel from "../src/models/subscription.model";
import { ConsultationService } from "../src/services/consultations/consultation.service";
import { creditService } from "../src/services/entitlements/credit.service";
import {
    EBillingMode,
    EBillingProvider,
    ECreditType,
    EConsultationPaymentMode,
    EPlanCode,
    ESubscriptionStatus,
    ESubscriptionTier,
} from "../src/types/subscription.types";
import { CallbackRequestStatusEnum } from "../src/types/consultation.types";

jest.setTimeout(120000);

const service = new ConsultationService();
const EXPERT_ID = "5f0000000000000000000aaa";

/** A premium user with a live subscription and a granted credit bucket. */
async function premiumUser(credits = { expert: 1, careManager: 1 }) {
    const periodEnd = new Date(Date.now() + 30 * 86_400_000);
    const user = await UserModel.create({
        mobile_number: `9${Math.floor(Math.random() * 1_000_000_000)}`,
        subscription: {
            tier: ESubscriptionTier.PREMIUM,
            planCode: EPlanCode.MONTHLY,
            currentPeriodEnd: periodEnd,
            hasUsedTrial: true,
        },
    });

    const subscription = await subscriptionModel.create({
        user_id: user._id,
        planCode: EPlanCode.MONTHLY,
        tier: ESubscriptionTier.PREMIUM,
        status: ESubscriptionStatus.ACTIVE,
        billingMode: EBillingMode.MANUAL,
        provider: EBillingProvider.RAZORPAY_ORDERS,
        currentPeriodStart: new Date(),
        currentPeriodEnd: periodEnd,
        isCurrent: true,
    });

    await creditService.grantForPlan({
        userId: user._id,
        subscriptionId: subscription._id,
        credits,
        expiresAt: periodEnd,
    });

    await UserModel.findByIdAndUpdate(user._id, {
        $set: { "subscription.subscription_id": subscription._id },
    });

    return { user, subscription, periodEnd };
}

async function tierUser(tier: ESubscriptionTier) {
    return UserModel.create({
        mobile_number: `9${Math.floor(Math.random() * 1_000_000_000)}`,
        subscription: {
            tier,
            trialEndAt:
                tier === ESubscriptionTier.TRIAL ? new Date(Date.now() + 5 * 86_400_000) : null,
            hasUsedTrial: tier !== ESubscriptionTier.FREE,
        },
    });
}

async function makeCareManager() {
    return careManagerModel.create({
        name: "CM",
        email: "cm@example.com",
        phoneNumber: "9000000000",
    });
}

beforeAll(connectTestDb);
afterAll(closeTestDb);
beforeEach(clearTestDb);

describe("book expert with credit", () => {
    it("books and spends exactly one expert credit", async () => {
        const { user } = await premiumUser();

        const consultation = await service.bookExpertWithCredit(
            String(user._id),
            EXPERT_ID,
            new Date(),
        );

        expect(consultation).toBeTruthy();
        const stored = await consultationModel.findById((consultation as any)._id);
        expect(stored!.paymentMode).toBe(EConsultationPaymentMode.CREDIT);
        expect(stored!.credit_ledger_id).not.toBeNull();

        // Only the expert bucket moves.
        expect(await creditService.getBalances(user._id)).toEqual({
            expert: 0,
            careManager: 1,
        });
    });

    // Credits are a PREMIUM mechanism; these tiers use pay-per-session instead.
    it.each([ESubscriptionTier.FREE, ESubscriptionTier.TRIAL])(
        "refuses %s with NO_CREDITS",
        async (tier) => {
            const user = await tierUser(tier);
            await expect(
                service.bookExpertWithCredit(String(user._id), EXPERT_ID, new Date()),
            ).rejects.toMatchObject({ code: "NO_CREDITS" });
        },
    );

    it("refuses once the bucket is empty", async () => {
        const { user } = await premiumUser({ expert: 1, careManager: 0 });
        await service.bookExpertWithCredit(String(user._id), EXPERT_ID, new Date());

        await expect(
            service.bookExpertWithCredit(String(user._id), EXPERT_ID, new Date()),
        ).rejects.toThrow();
    });

    /**
     * A booking must never exist without the credit that paid for it — otherwise the
     * user gets a free consultation every time the spend fails.
     */
    it("leaves no orphan consultation when the spend fails", async () => {
        const { user } = await premiumUser({ expert: 1, careManager: 0 });
        await service.bookExpertWithCredit(String(user._id), EXPERT_ID, new Date());

        await service
            .bookExpertWithCredit(String(user._id), EXPERT_ID, new Date())
            .catch(() => undefined);

        // Exactly one consultation: the successful one. The rolled-back attempt is gone.
        expect(await consultationModel.countDocuments({ userId: user._id })).toBe(1);
    });

    it("lets only one of four parallel bookings win on a single credit", async () => {
        const { user } = await premiumUser({ expert: 1, careManager: 0 });

        const results = await Promise.all(
            Array.from({ length: 4 }, () =>
                service
                    .bookExpertWithCredit(String(user._id), EXPERT_ID, new Date())
                    .then(() => "ok" as const)
                    .catch(() => "denied" as const),
            ),
        );

        expect(results.filter((r) => r === "ok")).toHaveLength(1);
        expect(await creditService.getBalance(user._id, ECreditType.EXPERT)).toBe(0);
        expect(await consultationModel.countDocuments({ userId: user._id })).toBe(1);
    });
});

describe("care manager callback", () => {
    it("spends a care-manager credit for a premium user", async () => {
        const { user } = await premiumUser();
        const cm = await makeCareManager();

        await service.requestCallback(String(user._id), String(cm._id), new Date());

        expect(await creditService.getBalances(user._id)).toEqual({
            expert: 1,
            careManager: 0,
        });
    });

    /**
     * The capability is open at every tier now, but the credit route still needs a
     * credit. FREE and TRIAL have no care-manager bucket by construction, so this route
     * refuses with NO_CREDITS — not LOCKED_FEATURE — and the app sends them through
     * Razorpay instead. Exactly how experts have always behaved.
     */
    it.each([ESubscriptionTier.FREE, ESubscriptionTier.TRIAL])(
        "refuses the credit route with NO_CREDITS for %s",
        async (tier) => {
            const user = await tierUser(tier);
            const cm = await makeCareManager();

            await expect(
                service.requestCallback(String(user._id), String(cm._id), new Date()),
            ).rejects.toMatchObject({ code: "NO_CREDITS" });

            // No booking is left behind for a call that was never paid for.
            expect(await consultationModel.countDocuments({ userId: user._id })).toBe(0);
        },
    );
});

describe("refund on UNHANDLED", () => {
    it("returns the credit and records it as a new ledger row", async () => {
        const { user } = await premiumUser();
        const consultation = await service.bookExpertWithCredit(
            String(user._id),
            EXPERT_ID,
            new Date(),
        );
        expect(await creditService.getBalance(user._id, ECreditType.EXPERT)).toBe(0);

        await service.markUnhandled(String((consultation as any)._id));

        expect(await creditService.getBalance(user._id, ECreditType.EXPERT)).toBe(1);

        // Append-only: the CONSUME row survives alongside the REFUND.
        const rows = await consultationCreditModel
            .find({ user_id: user._id, type: ECreditType.EXPERT })
            .sort({ seq: 1 });
        expect(rows.map((r) => r.reason)).toEqual(["GRANT", "CONSUME", "REFUND"]);

        const stored = await consultationModel.findById((consultation as any)._id);
        expect(stored!.requestStatus).toBe(CallbackRequestStatusEnum.UNHANDLED);
    });

    // Calling it twice must not mint a credit out of nothing.
    it("is idempotent", async () => {
        const { user } = await premiumUser();
        const consultation = await service.bookExpertWithCredit(
            String(user._id),
            EXPERT_ID,
            new Date(),
        );

        const id = String((consultation as any)._id);
        await service.markUnhandled(id);
        await service.markUnhandled(id);

        expect(await creditService.getBalance(user._id, ECreditType.EXPERT)).toBe(1);
    });

    it("refunds the care-manager bucket for a care-manager callback", async () => {
        const { user } = await premiumUser();
        const cm = await makeCareManager();
        await service.requestCallback(String(user._id), String(cm._id), new Date());

        const consultation = await consultationModel.findOne({ userId: user._id });
        await service.markUnhandled(String(consultation!._id));

        expect(await creditService.getBalances(user._id)).toEqual({
            expert: 1,
            careManager: 1,
        });
    });

    // A pay-per-session booking refunds through the gateway, not the ledger.
    it("does not touch the ledger for a PAID consultation", async () => {
        const { user } = await premiumUser();
        const paid = await consultationModel.create({
            userId: user._id,
            consultatorId: EXPERT_ID,
            consultationType: "EXPERT",
            requestStatus: CallbackRequestStatusEnum.PENDING,
            preferred_consultation_date: new Date(),
            paymentMode: EConsultationPaymentMode.PAID,
            credit_ledger_id: null,
        });

        await service.markUnhandled(String(paid._id));

        expect(await creditService.getBalance(user._id, ECreditType.EXPERT)).toBe(1);
    });
});
