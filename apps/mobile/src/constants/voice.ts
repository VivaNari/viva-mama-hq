/**
 * Read-aloud voice choices (BUG-005). The core API (src/constants/voice.ts) and the
 * chatbot (app/speech/sarvam.py) keep the same ids: change all three together.
 */
export const VOICE_SPEAKERS = ['simran', 'pooja', 'ishita', 'suhani', 'rupali', 'kavya'] as const;
export const VOICE_PACES = ['slow', 'normal', 'fast'] as const;

/**
 * About how many new replies she can listen to a day, shown on the voice screen. The
 * real limit is the chatbot's TTS_DAILY_CHAR_LIMIT (20,000 characters, India time) at
 * about 750 characters a reply: change both together.
 */
export const VOICE_DAILY_REPLIES = 25;

export type VoiceSpeaker = (typeof VOICE_SPEAKERS)[number];
export type VoicePace = (typeof VOICE_PACES)[number];

export interface VoicePreferences {
  speaker: VoiceSpeaker;
  pace: VoicePace;
}

export const DEFAULT_VOICE_PREFERENCES: VoicePreferences = {
  speaker: 'simran',
  pace: 'normal',
};

/**
 * Her speed choice for the phone's own voice (expo-speech, 1.0 = normal). That voice is
 * only a silent stand-in when the server can't be reached; she never chooses it.
 */
export const DEVICE_RATE: Record<VoicePace, number> = { slow: 0.85, normal: 1.0, fast: 1.2 };

/** Her saved choices with the defaults filled in, whatever was stored. */
export const resolveVoicePreferences = (stored: unknown): VoicePreferences => {
  const s = (stored && typeof stored === 'object' ? stored : {}) as Partial<VoicePreferences>;
  return {
    speaker: VOICE_SPEAKERS.includes(s.speaker as VoiceSpeaker)
      ? (s.speaker as VoiceSpeaker)
      : DEFAULT_VOICE_PREFERENCES.speaker,
    pace: VOICE_PACES.includes(s.pace as VoicePace) ? (s.pace as VoicePace) : DEFAULT_VOICE_PREFERENCES.pace,
  };
};
