/**
 * Read-aloud voice choices (BUG-005). The chatbot's app/speech/sarvam.py and the app's
 * src/constants/voice.ts keep the same ids: change all three together.
 */
export const VOICE_SPEAKERS = ["simran", "pooja", "ishita", "suhani", "rupali", "kavya"] as const;
export const VOICE_PACES = ["slow", "normal", "fast"] as const;

export type VoiceSpeaker = (typeof VOICE_SPEAKERS)[number];
export type VoicePace = (typeof VOICE_PACES)[number];

export interface IVoicePreferences {
    speaker: VoiceSpeaker;
    pace: VoicePace;
}

export const DEFAULT_VOICE_PREFERENCES: IVoicePreferences = {
    speaker: "simran",
    pace: "normal",
};

/** Her saved choices with the defaults filled in, whatever is stored. */
export const resolveVoicePreferences = (stored: unknown): IVoicePreferences => {
    const s = (stored && typeof stored === "object" ? stored : {}) as Partial<IVoicePreferences>;
    return {
        speaker: VOICE_SPEAKERS.includes(s.speaker as VoiceSpeaker)
            ? (s.speaker as VoiceSpeaker)
            : DEFAULT_VOICE_PREFERENCES.speaker,
        pace: VOICE_PACES.includes(s.pace as VoicePace)
            ? (s.pace as VoicePace)
            : DEFAULT_VOICE_PREFERENCES.pace,
    };
};
