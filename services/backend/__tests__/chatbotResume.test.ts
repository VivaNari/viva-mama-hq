jest.mock(require.resolve("../src/config/firebase"), () => ({ __esModule: true, default: null }));
jest.mock(require.resolve("../src/config/redis.config"), () => ({ __esModule: true }));
jest.mock("razorpay", () =>
    jest.fn().mockImplementation(() => ({ orders: { create: jest.fn() } })),
);
jest.mock("../src/services/llm/llm.service", () => ({
    __esModule: true,
    default: jest.fn().mockImplementation(() => ({ sendUserQuery: jest.fn(), sendNameQuery: jest.fn() })),
}));

import ChatFlowAIService from "../src/services/chat-system/chat-flow-ai.service";

/**
 * BUG-001: the greeting was sent again on every reconnect. Shown mid-chat it looked like a
 * reset, and as the newest AI message (no session) it made the app start a new chatbot
 * session, losing the mood check. A reconnect (`resume`) now gets no greeting.
 */
describe("chatbot SSE connection", () => {
    const user = { onboarding_data: { preferred_name: "Sumi" }, preferred_language: "en" } as any;

    const frames = async (resume?: boolean) => {
        const written: string[] = [];
        const res = { write: (s: string) => written.push(s) } as any;
        await new ChatFlowAIService().processAIFlowConnection(user, res, resume);
        return written;
    };

    it("greets her when the chat opens", async () => {
        const written = await frames();
        expect(written).toHaveLength(1);
        expect(written[0]).toContain("Sumi");
    });

    it("does not greet her again when the app reconnects", async () => {
        expect(await frames(true)).toHaveLength(0);
    });
});
