import { CHAT_SPEECH } from '../constants/endpoints';
import { VoicePace, VoiceSpeaker } from '../constants/voice';
import { SpeechLang } from '../utils/messageHelpers';
import apiClientInterceptor from './apiClientInterceptor';

/** Longer than the server's own limit, so its answer or error arrives first. */
const SPEECH_TIMEOUT_MS = 45_000;

/**
 * A saved reply as MP3 (base64) in her chosen natural voice (BUG-005). `text` is the
 * reply already prepared for speech; `messageId` proves it is one of her replies.
 * Throws on any failure: the caller then uses the phone's voice.
 */
export const getSpeechAudio = async (
  messageId: string,
  text: string,
  language: SpeechLang,
): Promise<string> => {
  const { data } = await apiClientInterceptor().post(
    CHAT_SPEECH,
    { messageId, text, language },
    { timeout: SPEECH_TIMEOUT_MS },
  );
  return data.data.audio;
};

/**
 * A question of her onboarding or baby onboarding as MP3 (base64) in her voice
 * (BUG-021). The server checks the run is hers and the question is in that flow.
 */
export const getQuestionSpeechAudio = async (
  flowInstanceId: string,
  nodeId: string,
  text: string,
  language: SpeechLang,
): Promise<string> => {
  const { data } = await apiClientInterceptor().post(
    CHAT_SPEECH,
    { flowInstanceId, nodeId, text, language },
    { timeout: SPEECH_TIMEOUT_MS },
  );
  return data.data.audio;
};

/** A short sample line in a voice, for the voice settings screen. */
export const getVoiceSample = async (
  speaker: VoiceSpeaker,
  pace: VoicePace,
  language: SpeechLang,
): Promise<string> => {
  const { data } = await apiClientInterceptor().post(
    CHAT_SPEECH,
    { sample: true, speaker, pace, language },
    { timeout: SPEECH_TIMEOUT_MS },
  );
  return data.data.audio;
};
