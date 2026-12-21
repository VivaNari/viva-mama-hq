import Joi from "joi";
import { VOICE_PACES, VOICE_SPEAKERS } from "../../../../constants/voice";

/** A reply to read in the natural voice, or a voice sample for the settings screen. */
export const speechValidator = Joi.object({
    sample: Joi.boolean().default(false),
    // The saved reply being read: proves the text is one of her replies.
    messageId: Joi.when("sample", {
        is: true,
        then: Joi.any().strip(),
        otherwise: Joi.string().hex().length(24).required(),
    }),
    // The reply as the app prepared it for speech (no Markdown, numbers in words).
    text: Joi.when("sample", {
        is: true,
        then: Joi.any().strip(),
        otherwise: Joi.string().trim().min(1).max(6000).required(),
    }),
    language: Joi.string().valid("hi-IN", "en-IN").required(),
    // Only for a sample: the voice she is trying out. A reply uses her saved choice.
    speaker: Joi.string().valid(...VOICE_SPEAKERS),
    pace: Joi.string().valid(...VOICE_PACES),
});
