/**
 * BUG-005: a reply read in her natural voice. Only her own saved replies, in her saved
 * voice and speed; a sample may try any listed voice; failures tell the app to use the
 * phone's voice. Voice choices are saved through update-user-data.
 *
 * Run:  npx jest chatSpeech.test
 */

jest.mock(require.resolve("../src/config/firebase"), () => ({ __esModule: true, default: null }));
jest.mock(require.resolve("../src/config/redis.config"), () => ({ __esModule: true }));
jest.mock("razorpay", () =>
    jest.fn().mockImplementation(() => ({ orders: { create: jest.fn() } })),
);
const mockSynthesize = jest.fn();
jest.mock("../src/services/llm/llm.service", () => ({
    __esModule: true,
    default: jest.fn().mockImplementation(() => ({
        sendUserQuery: jest.fn(),
        sendNameQuery: jest.fn(),
        transliterateForSpeech: jest.fn(),
        synthesizeSpeech: mockSynthesize,
    })),
}));

import jwt from "jsonwebtoken";
import request from "supertest";

import { clearTestDb, closeTestDb, connectTestDb } from "./helpers/db";
import app from "../src/app";
import env from "../src/config/env";
import messageModel from "../src/models/message.model";
import flowDefinitionModel from "../src/models/flowDefinition.model";
import flowInstanceModel from "../src/models/flowInstance.model";
import UserModel from "../src/models/user.model";
import { MessageRoleEnum } from "../src/types/chat.types";
import { EUserCategory } from "../src/types/user.types";

jest.setTimeout(120000);

const URL = "/api/v1/chat-flow/speech";

const makeUser = async (voice_preferences: unknown = null) => {
    const user = await UserModel.create({
        mobile_number: `9${Math.floor(100000000 + Math.random() * 899999999)}`,
        user_category: EUserCategory.NP,
        onboarding_data: { preferred_name: "Asha" },
        voice_preferences,
    });
    const auth = `Bearer ${jwt.sign({ _id: user._id.toString() }, env.JWT_SECRET as string)}`;
    return { id: user._id.toString(), auth };
};

const reply = async (userId: string) =>
    (
        await messageModel.create({ userId, role: MessageRoleEnum.ASSITANT, text: "Rest well." })
    )._id.toString();

const guidedRun = async (userId: string, slug = "onboarding-flow-v3") => {
    const def = await flowDefinitionModel.create({
        slug,
        version: 1,
        status: "PUBLISHED",
        nodes: [{ id: "name", nodeType: "QUESTION_FREE_TEXT", text: "What is your name?" }],
    } as any);
    const run = await flowInstanceModel.create({ userId, flowDefId: def._id, flowSlug: slug } as any);
    return run._id.toString();
};

describe("POST /chat-flow/speech", () => {
    beforeAll(connectTestDb);
    afterEach(async () => {
        await clearTestDb();
        mockSynthesize.mockReset();
    });
    afterAll(closeTestDb);

    it("reads her own reply in her saved voice and speed", async () => {
        const u = await makeUser({ speaker: "kavya", pace: "slow" });
        mockSynthesize.mockResolvedValueOnce({ audioBase64: "QUJD", mimeType: "audio/mpeg", cached: false });
        const res = await request(app)
            .post(URL)
            .set("Authorization", u.auth)
            .send({ messageId: await reply(u.id), text: "Rest well.", language: "en-IN" });
        expect(res.status).toBe(200);
        expect(res.body.data).toEqual({ audio: "QUJD", mimeType: "audio/mpeg" });
        expect(mockSynthesize).toHaveBeenCalledWith(
            expect.objectContaining({ voice: "kavya", pace: "slow", userId: u.id, text: "Rest well." }),
        );
    });

    it("uses the default voice when she has not chosen one", async () => {
        const u = await makeUser();
        mockSynthesize.mockResolvedValueOnce({ audioBase64: "QUJD", mimeType: "audio/mpeg", cached: true });
        await request(app)
            .post(URL)
            .set("Authorization", u.auth)
            .send({ messageId: await reply(u.id), text: "Rest well.", language: "en-IN" });
        expect(mockSynthesize).toHaveBeenCalledWith(expect.objectContaining({ voice: "simran", pace: "normal" }));
    });

    it("refuses another user's reply", async () => {
        const owner = await makeUser();
        const other = await makeUser();
        const res = await request(app)
            .post(URL)
            .set("Authorization", other.auth)
            .send({ messageId: await reply(owner.id), text: "Rest well.", language: "en-IN" });
        expect(res.status).toBe(404);
        expect(mockSynthesize).not.toHaveBeenCalled();
    });

    it("plays a sample of any listed voice without a reply", async () => {
        const u = await makeUser();
        mockSynthesize.mockResolvedValueOnce({ audioBase64: "QUJD", mimeType: "audio/mpeg", cached: true });
        const res = await request(app)
            .post(URL)
            .set("Authorization", u.auth)
            .send({ sample: true, language: "hi-IN", speaker: "rupali", pace: "fast" });
        expect(res.status).toBe(200);
        expect(mockSynthesize).toHaveBeenCalledWith(
            expect.objectContaining({ sample: true, voice: "rupali", pace: "fast" }),
        );
    });

    it.each([
        ["no messageId", { text: "x", language: "en-IN" }],
        ["unknown voice", { sample: true, language: "en-IN", speaker: "nobody" }],
        ["unknown language", { sample: true, language: "fr-FR" }],
    ])("rejects %s", async (_n, body) => {
        const u = await makeUser();
        const res = await request(app).post(URL).set("Authorization", u.auth).send(body);
        expect(res.status).toBe(400);
        expect(mockSynthesize).not.toHaveBeenCalled();
    });

    it.each([
        [429, 429],
        [503, 503],
        [500, 503],
    ])("chatbot %s answers %s so the app uses the phone voice", async (chatbot, expected) => {
        const u = await makeUser();
        mockSynthesize.mockRejectedValueOnce({ response: { status: chatbot } });
        const res = await request(app)
            .post(URL)
            .set("Authorization", u.auth)
            .send({ messageId: await reply(u.id), text: "Rest well.", language: "en-IN" });
        expect(res.status).toBe(expected);
    });
    describe("onboarding questions (BUG-021)", () => {
        it("reads a question of her own onboarding in her voice", async () => {
            const u = await makeUser({ speaker: "pooja", pace: "normal" });
            mockSynthesize.mockResolvedValueOnce({ audioBase64: "QUJD", mimeType: "audio/mpeg", cached: false });
            const res = await request(app)
                .post(URL)
                .set("Authorization", u.auth)
                .send({ flowInstanceId: await guidedRun(u.id), nodeId: "name", text: "What is your name?", language: "en-IN" });
            expect(res.status).toBe(200);
            expect(mockSynthesize).toHaveBeenCalledWith(
                expect.objectContaining({ voice: "pooja", text: "What is your name?" }),
            );
        });

        it("reads a baby onboarding question", async () => {
            const u = await makeUser();
            mockSynthesize.mockResolvedValueOnce({ audioBase64: "QUJD", mimeType: "audio/mpeg", cached: true });
            const res = await request(app)
                .post(URL)
                .set("Authorization", u.auth)
                .send({ flowInstanceId: await guidedRun(u.id, "baby-onboarding-v1"), nodeId: "name", text: "Baby's name?", language: "en-IN" });
            expect(res.status).toBe(200);
        });

        it.each([
            ["another user's run", "other", "onboarding-flow-v3", "name"],
            ["a flow that is not onboarding", "own", "weekly-checkin-v1", "name"],
            ["an unknown question", "own", "onboarding-flow-v3", "nope"],
        ])("refuses %s", async (_n, whose, slug, nodeId) => {
            const u = await makeUser();
            const owner = whose === "own" ? u : await makeUser();
            const res = await request(app)
                .post(URL)
                .set("Authorization", u.auth)
                .send({ flowInstanceId: await guidedRun(owner.id, slug), nodeId, text: "x", language: "en-IN" });
            expect(res.status).toBe(404);
            expect(mockSynthesize).not.toHaveBeenCalled();
        });

        it("needs the question id with the run", async () => {
            const u = await makeUser();
            const res = await request(app)
                .post(URL)
                .set("Authorization", u.auth)
                .send({ flowInstanceId: await guidedRun(u.id), text: "x", language: "en-IN" });
            expect(res.status).toBe(400);
        });
    });
});

describe("PUT /user/update-user-data voice_preferences", () => {
    beforeAll(connectTestDb);
    afterEach(clearTestDb);
    afterAll(closeTestDb);

    it("saves a change and keeps the rest", async () => {
        const u = await makeUser({ speaker: "kavya", pace: "slow" });
        const res = await request(app)
            .put("/api/v1/user/update-user-data")
            .set("Authorization", u.auth)
            .send({ voice_preferences: { pace: "fast" } });
        expect(res.status).toBe(200);
        const saved = await UserModel.findById(u.id).lean();
        expect(saved?.voice_preferences).toEqual({ speaker: "kavya", pace: "fast" });
    });

    it.each([
        [{ speaker: "nobody" }],
        [{ engine: "device" }],
        [{ speaker: "shubh" }],
        [{ speaker: "priya" }],
        [{ pace: "normal", extra: 1 }],
        ["priya"],
    ])("rejects %p", async (voice_preferences) => {
        const u = await makeUser();
        const res = await request(app)
            .put("/api/v1/user/update-user-data")
            .set("Authorization", u.auth)
            .send({ voice_preferences });
        expect(res.status).toBe(400);
    });

});
