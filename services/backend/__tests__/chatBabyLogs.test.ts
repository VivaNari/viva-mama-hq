/**
 * BUG-016: baby logs from the Viva AI chat (diaper, feed, vaccine, growth).
 * The chatbot proposes, prepare() picks the child and the doses, and her Yes saves
 * through the baby log screens' own services.
 *
 * Run:  npx jest chatBabyLogs
 */

jest.mock(require.resolve("../src/config/firebase"), () => ({ __esModule: true, default: null }));
jest.mock(require.resolve("../src/config/redis.config"), () => ({ __esModule: true }));
jest.mock("razorpay", () =>
    jest.fn().mockImplementation(() => ({ orders: { create: jest.fn() } })),
);

import { Types } from "mongoose";

import { clearTestDb, closeTestDb, connectTestDb } from "./helpers/db";
import conversationModel from "../src/models/conversation.model";
import diaperLogModel from "../src/models/diaper-log.model";
import feedingLogModel from "../src/models/feeding-log.model";
import growthLogModel from "../src/models/growth-log.model";
import messageModel from "../src/models/message.model";
import UserModel from "../src/models/user.model";
import vaccinationLogModel from "../src/models/vaccination-log.model";
import { getISTCalendarDate } from "../src/services/date/date.service";
import ChatLogProposalService from "../src/services/mother-log/chat-log-proposal.service";
import { MessageRoleEnum, MessageTypeEnum } from "../src/types/chat.types";
import {
    EChildOnboardingStatus,
    ESex,
    EUserCategory,
    EVaccinationSector,
} from "../src/types/user.types";

jest.setTimeout(120000);

const service = new ChatLogProposalService();
const DOB = new Date(Date.now() - 42 * 24 * 60 * 60 * 1000); // 6 weeks old

async function createMother(names: string[] = ["Riya"], sector = EVaccinationSector.PUBLIC) {
    const childs = names.map((name) => ({
        _id: new Types.ObjectId(),
        name,
        date_of_birth: DOB,
        sex: ESex.FEMALE,
        onboarding_status: EChildOnboardingStatus.COMPLETED,
        vaccination_sector: sector,
    }));
    const user = await UserModel.create({
        mobile_number: `9${Math.floor(100000000 + Math.random() * 899999999)}`,
        user_category: EUserCategory.PP,
        onboarding_data: { preferred_name: "Meera" },
        childs,
    });
    return { userId: user._id.toString(), childIds: childs.map((c) => c._id.toString()) };
}

/** Prepare the proposals onto a card message and say yes to every item. */
async function confirmAll(userId: string, raw: unknown[]) {
    const pendingLogs = await service.prepare(userId, raw);
    const conversation = await conversationModel.create({ userId, title: "Chat", chatMode: "AI_ONLY" });
    const message = await messageModel.create({
        conversationId: conversation._id,
        userId,
        role: MessageRoleEnum.ASSITANT,
        type: MessageTypeEnum.AI,
        text: "Shall I save this?",
        pendingLogs,
    });
    for (const item of pendingLogs) {
        await service.confirm({
            userId,
            messageId: String(message._id),
            proposalId: String(item._id),
            accept: true,
        });
    }
    return pendingLogs;
}

beforeAll(connectTestDb);
afterAll(closeTestDb);
beforeEach(clearTestDb);

describe("choosing the child", () => {
    it("uses her only child and shows the name on the card", async () => {
        const { userId, childIds } = await createMother();
        const [item] = await service.prepare(userId, [
            { logType: "diaper", fields: { kind: "dirty" } },
        ]);
        expect(String(item?.childId)).toBe(childIds[0]);
        expect(item?.fields.childName).toBe("Riya");
    });

    it("uses the child she named when she has two", async () => {
        const { userId, childIds } = await createMother(["Riya", "Arjun"]);
        const [item] = await service.prepare(userId, [
            { logType: "diaper", fields: { kind: "wet" }, childName: "arjun" },
        ]);
        expect(String(item?.childId)).toBe(childIds[1]);
    });

    it("drops it when she has two and named neither, or has no child", async () => {
        const two = await createMother(["Riya", "Arjun"]);
        expect(await service.prepare(two.userId, [{ logType: "diaper", fields: { kind: "wet" } }])).toEqual([]);

        const none = await createMother([]);
        expect(await service.prepare(none.userId, [{ logType: "diaper", fields: { kind: "wet" } }])).toEqual([]);
    });

    it("cannot reach another mother's child by name", async () => {
        await createMother(["Arjun"]);
        const { userId } = await createMother(["Riya"]);
        expect(
            await service.prepare(userId, [{ logType: "diaper", fields: { kind: "wet" }, childName: "Arjun" }]),
        ).toEqual([]);
    });

    it("rejects a child name on her own logs", async () => {
        const { userId } = await createMother();
        expect(
            await service.prepare(userId, [{ logType: "bp", fields: { systolic: 118, diastolic: 80 }, childName: "Riya" }]),
        ).toEqual([]);
    });
});

describe("vaccines", () => {
    it("expands the 6-week visit on the government schedule", async () => {
        const { userId } = await createMother();
        const [item] = await service.prepare(userId, [
            { logType: "vaccine", fields: { visit: { unit: "week", n: 6 } } },
        ]);
        expect(item?.fields.vaccineKeys).toEqual([
            "pentavalent_1",
            "opv_1",
            "rotavirus_rvv_1",
            "pcv_1",
            "fipv_ipv_1",
        ]);
    });

    it("expands the 6-week visit on the private schedule", async () => {
        const { userId } = await createMother(["Riya"], EVaccinationSector.PRIVATE);
        const [item] = await service.prepare(userId, [
            { logType: "vaccine", fields: { visit: { unit: "week", n: 6 } } },
        ]);
        expect(item?.fields.vaccineKeys).toContain("dtwp_dtap_1");
        expect(item?.fields.vaccineKeys).not.toContain("pentavalent_1");
    });

    it("maps a named vaccine to its next dose and skips recorded ones", async () => {
        const { userId, childIds } = await createMother();
        await vaccinationLogModel.create({
            userId,
            childId: childIds[0],
            vaccineKey: "bcg",
            givenOn: getISTCalendarDate(),
        });
        await vaccinationLogModel.create({
            userId,
            childId: childIds[0],
            vaccineKey: "opv_birth",
            givenOn: getISTCalendarDate(),
        });

        const [item] = await service.prepare(userId, [
            { logType: "vaccine", fields: { vaccines: [{ family: "opv" }, { family: "pcv", dose: 1 }] } },
        ]);
        expect(item?.fields.vaccineKeys).toEqual(["opv_1", "pcv_1"]);

        // Only BCG, already given: nothing new, no card.
        expect(
            await service.prepare(userId, [{ logType: "vaccine", fields: { vaccines: [{ family: "bcg" }] } }]),
        ).toEqual([]);
    });
});

describe("saving on yes", () => {
    it("writes a diaper entry per count", async () => {
        const { userId, childIds } = await createMother();
        await confirmAll(userId, [{ logType: "diaper", fields: { kind: "wet", count: 2 } }]);
        const log = await diaperLogModel.findOne({ userId, childId: childIds[0] }).lean();
        expect(log?.entries).toHaveLength(2);
    });

    it("writes a bottle feed and a breastfeed", async () => {
        const { userId, childIds } = await createMother();
        await confirmAll(userId, [
            { logType: "baby_feed", fields: { milkSource: "formula", deliveryMethod: "bottle", ml: 60 } },
            {
                logType: "baby_feed",
                fields: { milkSource: "breastmilk", deliveryMethod: "direct", side: "left", minutes: 15 },
            },
        ]);
        const log = await feedingLogModel.findOne({ userId, childId: childIds[0] }).lean();
        expect(log?.feeds).toHaveLength(2);
        expect(log?.feeds?.map((f: any) => f.ml ?? f.minutes)).toEqual([60, 15]);
    });

    it("records each dose of a visit as given today", async () => {
        const { userId, childIds } = await createMother();
        await confirmAll(userId, [{ logType: "vaccine", fields: { visit: { unit: "week", n: 6 } } }]);
        const doses = await vaccinationLogModel.find({ userId, childId: childIds[0] }).lean();
        expect(doses).toHaveLength(5);
        expect(doses.every((d) => d.givenOn.getTime() === getISTCalendarDate().getTime())).toBe(true);
    });

    it("keeps a length logged earlier today when she adds the weight", async () => {
        const { userId, childIds } = await createMother();
        await confirmAll(userId, [{ logType: "baby_growth", fields: { length_cm: 55 } }]);
        await confirmAll(userId, [{ logType: "baby_growth", fields: { weight_kg: 4.2 } }]);
        const log = await growthLogModel.findOne({ userId, childId: childIds[0] }).lean();
        expect(log?.measurements?.weight_kg).toBe(4.2);
        expect(log?.measurements?.length_cm).toBe(55);
    });
});
