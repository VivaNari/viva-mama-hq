jest.mock(require.resolve("../src/config/firebase"), () => ({ __esModule: true, default: null }));
jest.mock(require.resolve("../src/config/redis.config"), () => ({ __esModule: true }));

import { firstNodeAfterIntro } from "../src/services/chat-system/chat-flow.service";

/**
 * BUG-003: the app now shows the intro slides right before onboarding, so the onboarding
 * chat starts at the first question instead of repeating them as the "intro" message.
 */
describe("firstNodeAfterIntro", () => {
    const flow = (startNodeId: string, nodes: Array<{ id: string; next?: string | null }>) =>
        ({ startNodeId, nodes }) as any;

    it("starts onboarding at the node after the intro message", () => {
        expect(firstNodeAfterIntro(flow("intro", [{ id: "intro", next: "name" }, { id: "name" }]))).toBe("name");
    });

    it("keeps a flow that does not open with the intro as it is", () => {
        expect(firstNodeAfterIntro(flow("child_name", [{ id: "child_name", next: "x" }]))).toBe("child_name");
    });

    it("keeps the intro when it has no next node, or one that does not exist", () => {
        expect(firstNodeAfterIntro(flow("intro", [{ id: "intro", next: null }]))).toBe("intro");
        expect(firstNodeAfterIntro(flow("intro", [{ id: "intro", next: "gone" }]))).toBe("intro");
    });
});
