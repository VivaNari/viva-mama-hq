import { useCallback, useEffect, useRef, useState } from "react";
import { Alert, Linking, Platform } from "react-native";
import { useTranslation } from "react-i18next";
import Toast from "react-native-toast-message";
import {
  ExpoSpeechRecognitionErrorCode,
  ExpoSpeechRecognitionModule,
  useSpeechRecognitionEvent,
} from "expo-speech-recognition";

import { AnalyticsEvent, track } from "../analytics";
import { SpeechLang } from "../utils/messageHelpers";

/** Google's recognizer: the engine behind Gboard voice typing. */
const GOOGLE_RECOGNIZER = "com.google.android.googlequicksearchbox";

interface Options {
  /** Language to listen in. */
  lang: SpeechLang;
  /** The text already in the box when she taps the mic; what she says is added after it. */
  getBaseText: () => string;
  /** Called with the full box text on every partial and final result. */
  onTranscript: (text: string) => void;
  /** Runs just before the mic opens, e.g. to stop a reply being read aloud. */
  onBeforeStart?: () => void;
}

/** Recognizer errors that need a message, and which one. Others (aborted) are silent. */
const ERROR_MESSAGE_KEY: Partial<Record<ExpoSpeechRecognitionErrorCode, string>> = {
  "no-speech": "chat.voice.noSpeech",
  "speech-timeout": "chat.voice.noSpeech",
  "audio-capture": "chat.voice.noSpeech",
  network: "chat.voice.networkError",
  "language-not-supported": "chat.voice.languageUnavailable",
  "service-not-allowed": "chat.voice.recognitionUnavailable",
  busy: "chat.voice.recognitionUnavailable",
  client: "chat.voice.noSpeech",
  unknown: "chat.voice.noSpeech",
};

const joinText = (base: string, spoken: string) => {
  const head = base.trimEnd();
  const tail = spoken.trim();
  if (!head) return tail;
  if (!tail) return head;
  return `${head} ${tail}`;
};

/**
 * Tracker 12.1 (App & voice issues row 1): she speaks until she taps stop. Phones end a
 * recognition at the first pause, so listening is kept open (continuous mode where the
 * phone supports it, else a new session each time one ends) and only ends on her stop,
 * a long silence, or the overall limit.
 */
export const SILENCE_STOP_MS = 10_000;
export const MAX_LISTEN_MS = 120_000;
const RESTART_DELAY_MS = 150;
/** Errors after which another session is pointless; the rest just end one session. */
const SOFT_ERRORS = new Set(["no-speech", "speech-timeout", "client", "aborted"]);

/** Continuous recognition: iOS, and Android 13 (API 33) or later. */
const supportsContinuous = () =>
  Platform.OS === "ios" || (Platform.OS === "android" && Number(Platform.Version) >= 33);

/**
 * Speech-to-text for the chat box (expo-speech-recognition).
 *
 * On Android this uses Google's recognizer, the same engine as Gboard voice typing,
 * when the phone has it. iOS always uses Apple's recognizer. Words appear in the box
 * as she speaks; nothing is sent until she taps send, so she can fix a misheard word.
 * Tapping the mic again with words in the box adds to them (tracker 12.2).
 */
export function useSpeechToText({ lang, getBaseText, onTranscript, onBeforeStart }: Options) {
  const { t } = useTranslation();
  const [isListening, setIsListening] = useState(false);
  /** The box text so far: what was there before, plus every finished phrase. */
  const baseTextRef = useRef("");
  /** The last finished phrase of this session (iOS may repeat it in later results). */
  const lastFinalRef = useRef("");
  const gotTextRef = useRef(false);
  const sessionHadTextRef = useRef(false);
  const errorRef = useRef<string | null>(null);
  /** A recognition is running or about to restart. */
  const activeRef = useRef(false);
  /** She wants to keep talking: true from her tap on the mic until stop, send or a limit. */
  const wantRef = useRef(false);
  const startingRef = useRef(false);
  const silenceTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const limitTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const restartTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const langRef = useRef(lang);
  langRef.current = lang;
  const onTranscriptRef = useRef(onTranscript);
  onTranscriptRef.current = onTranscript;

  const clearTimers = () => {
    [silenceTimer, limitTimer, restartTimer].forEach((r) => {
      if (r.current) clearTimeout(r.current);
      r.current = null;
    });
  };

  /** A long pause ends it, as if she had tapped stop. */
  const armSilenceTimer = () => {
    if (silenceTimer.current) clearTimeout(silenceTimer.current);
    silenceTimer.current = setTimeout(() => {
      wantRef.current = false;
      ExpoSpeechRecognitionModule.stop();
    }, SILENCE_STOP_MS);
  };

  const pickAndroidServiceRef = useRef<() => string | undefined>(() => undefined);

  const startSession = () => {
    sessionHadTextRef.current = false;
    lastFinalRef.current = "";
    armSilenceTimer();
    ExpoSpeechRecognitionModule.start({
      lang: langRef.current,
      interimResults: true,
      continuous: supportsContinuous(),
      addsPunctuation: true,
      maxAlternatives: 1,
      androidRecognitionServicePackage: pickAndroidServiceRef.current(),
    });
  };

  useSpeechRecognitionEvent("start", () => {
    if (activeRef.current) setIsListening(true);
  });

  useSpeechRecognitionEvent("result", (event) => {
    if (!activeRef.current) return;
    let transcript = (event.results[0]?.transcript ?? "").trim();
    // iOS can repeat a finished phrase at the start of the next result.
    const last = lastFinalRef.current;
    if (last && transcript.startsWith(last)) transcript = transcript.slice(last.length).trim();
    if (!transcript) return;
    gotTextRef.current = true;
    sessionHadTextRef.current = true;
    armSilenceTimer();
    const text = joinText(baseTextRef.current, transcript);
    if (event.isFinal) {
      // A finished phrase is kept; the next phrase is added after it.
      baseTextRef.current = text;
      lastFinalRef.current = last ? `${last} ${transcript}` : transcript;
    }
    onTranscriptRef.current(text);
  });

  useSpeechRecognitionEvent("error", (event) => {
    if (!activeRef.current) return;
    errorRef.current = event.error;
    if (!SOFT_ERRORS.has(event.error)) wantRef.current = false;
    if (event.error === "aborted") return;
    if (event.error === "not-allowed") {
      showPermissionAlert();
      return;
    }
    // Nothing heard at all: say so and stop, rather than listen to silence.
    if (!gotTextRef.current && (event.error === "no-speech" || event.error === "speech-timeout")) {
      wantRef.current = false;
    }
    // A "no speech" error after words already reached the box is just the recognizer
    // timing out at a pause; she has her text, so say nothing.
    if (gotTextRef.current && SOFT_ERRORS.has(event.error)) return;
    const key = ERROR_MESSAGE_KEY[event.error];
    if (key) Toast.show({ type: "info", text1: t(key), position: "bottom" });
  });

  useSpeechRecognitionEvent("end", () => {
    if (!activeRef.current) return;
    // The phone ended the recognition at a pause: listen on while she has not stopped.
    // A whole session of silence after she spoke is a long pause: she is done.
    if (wantRef.current && gotTextRef.current && sessionHadTextRef.current) {
      restartTimer.current = setTimeout(() => {
        restartTimer.current = null;
        if (activeRef.current && wantRef.current) startSession();
      }, RESTART_DELAY_MS);
      return;
    }
    activeRef.current = false;
    wantRef.current = false;
    clearTimers();
    setIsListening(false);
    track(AnalyticsEvent.CHAT_VOICE_INPUT_ENDED, {
      lang: langRef.current,
      outcome: gotTextRef.current ? "text" : errorRef.current ?? "no-text",
    });
  });

  const showPermissionAlert = useCallback(() => {
    Alert.alert(t("chat.voice.permissionTitle"), t("chat.voice.permissionDenied"), [
      { text: t("common.cancel"), style: "cancel" },
      { text: t("chat.voice.openSettings"), onPress: () => Linking.openSettings() },
    ]);
  }, [t]);

  /** Prefer Google's recognizer on Android (e.g. over Samsung's Bixby default). */
  const pickAndroidService = (): string | undefined => {
    if (Platform.OS !== "android") return undefined;
    try {
      const services = ExpoSpeechRecognitionModule.getSpeechRecognitionServices();
      return services.includes(GOOGLE_RECOGNIZER) ? GOOGLE_RECOGNIZER : undefined;
    } catch {
      return undefined;
    }
  };

  pickAndroidServiceRef.current = pickAndroidService;

  const start = useCallback(async () => {
    // startingRef covers the permission prompt: a second tap while it is open must
    // not start a second recognition.
    if (activeRef.current || startingRef.current) return;

    if (!ExpoSpeechRecognitionModule.isRecognitionAvailable()) {
      Toast.show({ type: "info", text1: t("chat.voice.recognitionUnavailable"), position: "bottom" });
      return;
    }

    startingRef.current = true;
    let permission;
    try {
      permission = await ExpoSpeechRecognitionModule.requestPermissionsAsync();
    } finally {
      startingRef.current = false;
    }
    if (!permission.granted) {
      // Once refused for good the OS won't ask again; only Settings can change it.
      if (!permission.canAskAgain) showPermissionAlert();
      return;
    }

    onBeforeStart?.();
    baseTextRef.current = getBaseText();
    gotTextRef.current = false;
    errorRef.current = null;
    activeRef.current = true;
    wantRef.current = true;
    setIsListening(true);
    track(AnalyticsEvent.CHAT_VOICE_INPUT_STARTED, { lang });

    limitTimer.current = setTimeout(() => {
      wantRef.current = false;
      ExpoSpeechRecognitionModule.stop();
    }, MAX_LISTEN_MS);
    startSession();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [getBaseText, lang, onBeforeStart, showPermissionAlert, t]);

  /** Stop listening and keep what was heard. */
  const stop = useCallback(() => {
    if (!activeRef.current) return;
    wantRef.current = false;
    if (restartTimer.current) {
      // Between two sessions: nothing is running to stop, so finish here.
      clearTimers();
      activeRef.current = false;
      setIsListening(false);
      track(AnalyticsEvent.CHAT_VOICE_INPUT_ENDED, { lang: langRef.current, outcome: "text" });
      return;
    }
    ExpoSpeechRecognitionModule.stop();
  }, []);

  /** Stop listening and drop any result still on its way (e.g. she just tapped send). */
  const abort = useCallback(() => {
    if (!activeRef.current) return;
    activeRef.current = false;
    wantRef.current = false;
    clearTimers();
    setIsListening(false);
    ExpoSpeechRecognitionModule.abort();
  }, []);

  const toggle = useCallback(() => {
    if (activeRef.current) stop();
    else start();
  }, [start, stop]);

  // Release the mic if she leaves the chat mid-sentence.
  useEffect(() => () => {
    clearTimers();
    wantRef.current = false;
    if (activeRef.current) {
      activeRef.current = false;
      ExpoSpeechRecognitionModule.abort();
    }
  }, []);

  return { isListening, start, stop, abort, toggle };
}
