import { IFlowDefinition, IFlowNode } from "../../types/chat.types";

/** The onboarding flow's welcome message. It saves nothing; the app's slides say the same. */
export const INTRO_NODE_ID = "intro";

/**
 * Where onboarding starts when the app has already shown the intro slides (BUG-003): the
 * node after the intro message. Any flow that does not start on that message, or whose
 * intro has no next node, starts where it always did.
 */
export const firstNodeAfterIntro = (flowDefinition: IFlowDefinition): string => {
    const start = flowDefinition.startNodeId;
    if (start !== INTRO_NODE_ID) return start;
    const intro = flowDefinition.nodes.find((n: IFlowNode) => n.id === INTRO_NODE_ID);
    const next = intro?.next;
    return typeof next === "string" && next && flowDefinition.nodes.some((n: IFlowNode) => n.id === next)
        ? next
        : start;
};
