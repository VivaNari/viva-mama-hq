import Lucide from "@react-native-vector-icons/lucide";
import React, { useCallback, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import {
  ActivityIndicator,
  ScrollView,
  Text,
  TouchableOpacity,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Toast from "react-native-toast-message";

import { getVoiceSample } from "../api/speech.api";
import {
  DEFAULT_VOICE_PREFERENCES,
  VOICE_DAILY_REPLIES,
  VOICE_PACES,
  VOICE_SPEAKERS,
  VoicePreferences,
  VoiceSpeaker,
} from "../constants/voice";
import { colors } from "../public/assets/colors";
import { globalStyles } from "../public/styles";
import {
  audioPathFor,
  cachedAudio,
  playNaturalVoice,
  saveAudio,
  stopNaturalVoice,
} from "../utils/naturalVoice";
import {
  loadVoicePreferences,
  saveVoicePreferences,
} from "../utils/voicePreferences";

/**
 * Read-aloud voice settings (BUG-005): which voice, and how fast. Each change is saved at once. A sample plays the voice in the
 * app's language; it is cached, so trying a voice again costs nothing.
 */
const VoiceSettings: React.FC = () => {
  const { t, i18n } = useTranslation();
  const [prefs, setPrefs] = useState<VoicePreferences>(
    DEFAULT_VOICE_PREFERENCES,
  );
  const [loading, setLoading] = useState(true);
  const [sampling, setSampling] = useState<VoiceSpeaker | null>(null);
  const [playing, setPlaying] = useState<VoiceSpeaker | null>(null);
  const sampleRun = useRef(0);

  useEffect(() => {
    loadVoicePreferences()
      .then(setPrefs)
      .finally(() => setLoading(false));
    return () => {
      sampleRun.current += 1;
      stopNaturalVoice();
    };
  }, []);

  const update = useCallback(
    async (patch: Partial<VoicePreferences>) => {
      setPrefs(p => ({ ...p, ...patch }));
      try {
        setPrefs(await saveVoicePreferences(patch));
      } catch {
        // Kept on this phone; her account gets it with the next change.
        Toast.show({
          type: "info",
          text1: t("voiceSettings.saveFailed"),
          position: "bottom",
        });
      }
    },
    [t],
  );

  const playSample = useCallback(
    async (speaker: VoiceSpeaker) => {
      const run = ++sampleRun.current;
      stopNaturalVoice();
      setPlaying(null);
      if (playing === speaker) return; // second tap stops it
      const language = i18n.language?.startsWith("hi") ? "hi-IN" : "en-IN";
      setSampling(speaker);
      try {
        const path = audioPathFor(`sample-${language}`, speaker, prefs.pace);
        const uri =
          (await cachedAudio(path)) ??
          (await saveAudio(
            path,
            await getVoiceSample(speaker, prefs.pace, language),
          ));
        if (run !== sampleRun.current) return;
        await playNaturalVoice(uri, {
          onStart: () =>
            run === sampleRun.current &&
            (setSampling(null), setPlaying(speaker)),
          onDone: () => run === sampleRun.current && setPlaying(null),
          onError: () =>
            run === sampleRun.current && (setSampling(null), setPlaying(null)),
        });
      } catch {
        if (run !== sampleRun.current) return;
        setSampling(null);
        Toast.show({
          type: "error",
          text1: t("voiceSettings.sampleFailed"),
          position: "bottom",
        });
      }
    },
    [i18n.language, playing, prefs.pace, t],
  );

  const option = (
    key: string,
    label: string,
    active: boolean,
    onPress: () => void,
    desc?: string,
  ) => (
    <TouchableOpacity
      key={key}
      accessibilityRole="radio"
      accessibilityState={{ selected: active }}
      activeOpacity={0.7}
      onPress={onPress}
      style={{
        flex: 1,
        paddingVertical: 14,
        paddingHorizontal: 14,
        borderRadius: 12,
        borderWidth: 1.5,
        borderColor: active ? colors.darkPurple : colors.border,
        backgroundColor: active ? colors.lightPurple : colors.white,
      }}
    >
      <Text
        style={[
          globalStyles.fontSemiBold,
          { fontSize: 15, color: active ? colors.darkPurple : colors.text },
        ]}
      >
        {label}
      </Text>
      {desc ? (
        <Text
          style={[
            globalStyles.fontRegular,
            { fontSize: 12, color: colors.darkGray, marginTop: 2 },
          ]}
        >
          {desc}
        </Text>
      ) : null}
    </TouchableOpacity>
  );

  const heading = (text: string) => (
    <Text
      style={[
        globalStyles.fontBold,
        {
          fontSize: 16,
          color: colors.darkPurple,
          marginTop: 20,
          marginBottom: 10,
        },
      ]}
    >
      {text}
    </Text>
  );

  if (loading) {
    return (
      <SafeAreaView
        style={{ flex: 1, alignItems: "center", justifyContent: "center" }}
        edges={["bottom"]}
      >
        <ActivityIndicator color={colors.darkPurple} />
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView
      style={{ flex: 1, backgroundColor: colors.white }}
      edges={["bottom"]}
    >
      <ScrollView contentContainerStyle={{ padding: 20, paddingTop: 4 }}>
        {heading(t("voiceSettings.voice"))}
        <View style={{ gap: 8 }}>
          {VOICE_SPEAKERS.map(speaker => {
            const active = prefs.speaker === speaker;
            return (
              <View
                key={speaker}
                style={{ flexDirection: "row", alignItems: "center", gap: 8 }}
              >
                {option(
                  speaker,
                  t(`voiceSettings.speakers.${speaker}`),
                  active,
                  () => update({ speaker }),
                  t(`voiceSettings.captions.${speaker}`),
                )}
                <TouchableOpacity
                  accessibilityRole="button"
                  accessibilityLabel={t("voiceSettings.playSample", {
                    name: t(`voiceSettings.speakers.${speaker}`),
                  })}
                  onPress={() => playSample(speaker)}
                  hitSlop={8}
                  style={{
                    width: 48,
                    height: 48,
                    borderRadius: 24,
                    alignItems: "center",
                    justifyContent: "center",
                    backgroundColor: colors.lightPurple,
                  }}
                >
                  {sampling === speaker ? (
                    <ActivityIndicator color={colors.darkPurple} />
                  ) : (
                    <Lucide
                      name={playing === speaker ? "square" : "play"}
                      size={20}
                      color={colors.darkPurple}
                    />
                  )}
                </TouchableOpacity>
              </View>
            );
          })}
        </View>

        {heading(t("voiceSettings.speed"))}
        <View style={{ flexDirection: "row", gap: 8 }}>
          {VOICE_PACES.map(pace =>
            option(
              pace,
              t(`voiceSettings.pace.${pace}`),
              prefs.pace === pace,
              () => update({ pace }),
            ),
          )}
        </View>

        {/* The daily allowance, in replies rather than characters (BUG-005). */}
        <View
          accessibilityRole="text"
          style={{
            flexDirection: "row",
            gap: 10,
            marginTop: 24,
            padding: 14,
            borderRadius: 12,
            backgroundColor: colors.lightPurple,
          }}
        >
          <Lucide name="info" size={18} color={colors.darkPurple} style={{ marginTop: 2 }} />
          <View style={{ flex: 1, gap: 4 }}>
            <Text style={[globalStyles.fontSemiBold, { fontSize: 14, color: colors.darkPurple }]}>
              {t("voiceSettings.limitTitle")}
            </Text>
            <Text style={[globalStyles.fontRegular, { fontSize: 13, color: colors.text, lineHeight: 19 }]}>
              {t("voiceSettings.limitBody", { count: VOICE_DAILY_REPLIES })}
            </Text>
          </View>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
};

export default VoiceSettings;
