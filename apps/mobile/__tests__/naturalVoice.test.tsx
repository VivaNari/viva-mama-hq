/**
 * BUG-005: replies read in the natural voice (Sarvam through our server), her voice
 * settings, and the phone voice as the fallback.
 */
import AsyncStorage from "@react-native-async-storage/async-storage";
import { act, fireEvent, render, renderHook, waitFor } from "@testing-library/react-native";
import * as Speech from "expo-speech";
import React from "react";

import { getQuestionSpeechAudio, getSpeechAudio, getVoiceSample } from "../src/api/speech.api";
import { getUserData } from "../src/api/userData.api";
import { updateUserData } from "../src/api/updateuserData";
import { resolveVoicePreferences } from "../src/constants/voice";
import { useReadAloud } from "../src/hooks/useReadAloud";
import VoiceSettings from "../src/screens/VoiceSettings";
import { withSpokenTitles } from "../src/utils/messageHelpers";
import { clearVoicePreferences, loadVoicePreferences } from "../src/utils/voicePreferences";

jest.mock("../src/analytics", () => ({
  track: jest.fn(),
  AnalyticsEvent: { CHAT_READ_ALOUD_PLAYED: "chat_read_aloud_played" },
}));
jest.mock("../src/api/speech.api", () => ({
  getSpeechAudio: jest.fn(),
  getQuestionSpeechAudio: jest.fn(),
  getVoiceSample: jest.fn(),
}));
jest.mock("../src/api/speechText.api", () => ({ getSpeechText: jest.fn() }));
jest.mock("../src/api/userData.api", () => ({ getUserData: jest.fn() }));
jest.mock("../src/api/updateuserData", () => ({ updateUserData: jest.fn(() => Promise.resolve({})) }));

// The first render of a screen is slow on a busy machine.
jest.setTimeout(20000);

const audio = () => require("expo-audio");
const SAVED_ID = "65f0c0ffee0000000000abcd";

beforeEach(async () => {
  jest.clearAllMocks();
  audio().__players.length = 0;
  const files = require("expo-file-system/legacy").__files;
  Object.keys(files).forEach((k) => delete files[k]);
  await clearVoicePreferences();
  (getUserData as jest.Mock).mockResolvedValue({ data: { voice_preferences: null } });
});

describe("voice preferences", () => {
  it("fills in defaults and ignores unknown values", () => {
    expect(resolveVoicePreferences(null)).toEqual({ speaker: "simran", pace: "normal" });
    expect(resolveVoicePreferences({ speaker: "nobody", pace: "fast" })).toEqual({
      speaker: "simran",
      pace: "fast",
    });
  });

  it("comes from her account on a new phone, then from the phone", async () => {
    (getUserData as jest.Mock).mockResolvedValueOnce({
      data: { voice_preferences: { speaker: "kavya", pace: "slow" } },
    });
    expect((await loadVoicePreferences()).speaker).toBe("kavya");
    expect(await AsyncStorage.getItem("voice_preferences")).toContain("kavya");
    expect(getUserData).toHaveBeenCalledTimes(1);
  });
});

describe("titles are said in full", () => {
  it("English", () => {
    expect(withSpokenTitles("Ms. Pooja, see Dr. Rao", "en-IN")).toBe("Miss Pooja, see Doctor Rao");
  });
  it("Hindi", () => {
    expect(withSpokenTitles("Miss Pooja, Dr. राव से मिलें", "hi-IN")).toBe("मिस Pooja, डॉक्टर राव से मिलें");
  });
});

describe("useReadAloud with the natural voice", () => {
  it("plays a saved reply in the natural voice, and replays it from the phone", async () => {
    (getSpeechAudio as jest.Mock).mockResolvedValue("QUJD");
    const { result: hook } = renderHook(() => useReadAloud());
    await act(() => hook.current.toggle(SAVED_ID, "## Rest\n**Sleep** well."));

    expect(getSpeechAudio).toHaveBeenCalledWith(SAVED_ID, "Sleep well.", "en-IN");
    expect(Speech.speak).not.toHaveBeenCalled();
    expect(hook.current.speakingId).toBe(SAVED_ID);

    act(() => audio().__players[0].__finish());
    expect(hook.current.speakingId).toBeNull();

    await act(() => hook.current.toggle(SAVED_ID, "## Rest\n**Sleep** well."));
    expect(getSpeechAudio).toHaveBeenCalledTimes(1); // the saved file, no new request
    expect(audio().__players).toHaveLength(2);
  });

  it("falls back to the phone voice when the server fails", async () => {
    (getSpeechAudio as jest.Mock).mockRejectedValue(new Error("503"));
    const { result: hook } = renderHook(() => useReadAloud());
    await act(() => hook.current.toggle(SAVED_ID, "Sleep well."));
    expect(Speech.speak).toHaveBeenCalledWith("Sleep well.", expect.objectContaining({ rate: 1 }));
  });

  it("uses the phone voice for the greeting, which isn't saved", async () => {
    const { result: hook } = renderHook(() => useReadAloud());
    await act(() => hook.current.toggle("greeting-1", "Hello"));
    expect(getSpeechAudio).not.toHaveBeenCalled();
    expect(Speech.speak).toHaveBeenCalled();
  });

  it("always uses the natural voice for a saved reply, even with an old phone-voice choice saved", async () => {
    (getSpeechAudio as jest.Mock).mockResolvedValue("QUJD");
    await AsyncStorage.setItem(
      "voice_preferences",
      JSON.stringify({ engine: "device", speaker: "priya", pace: "slow" }),
    );
    const { result: hook } = renderHook(() => useReadAloud());
    await act(() => hook.current.toggle(SAVED_ID, "Sleep well."));
    expect(getSpeechAudio).toHaveBeenCalled();
    expect(Speech.speak).not.toHaveBeenCalled();
  });

  it("keeps her speed when the server can't be reached", async () => {
    (getSpeechAudio as jest.Mock).mockRejectedValue(new Error("offline"));
    await AsyncStorage.setItem("voice_preferences", JSON.stringify({ speaker: "priya", pace: "slow" }));
    const { result: hook } = renderHook(() => useReadAloud());
    await act(() => hook.current.toggle(SAVED_ID, "Sleep well."));
    expect(Speech.speak).toHaveBeenCalledWith("Sleep well.", expect.objectContaining({ rate: 0.85 }));
  });

  it("stops the natural voice on a second tap", async () => {
    (getSpeechAudio as jest.Mock).mockResolvedValue("QUJD");
    const { result: hook } = renderHook(() => useReadAloud());
    await act(() => hook.current.toggle(SAVED_ID, "Sleep well."));
    await act(() => hook.current.toggle(SAVED_ID, "Sleep well."));
    expect(audio().__players[0].remove).toHaveBeenCalled();
    expect(hook.current.speakingId).toBeNull();
  });
});

describe("onboarding questions in the natural voice (BUG-021)", () => {
  const RUN_ID = "65f0c0ffee0000000000beef";
  it("reads a guided question through the question endpoint, and caches it", async () => {
    (getQuestionSpeechAudio as jest.Mock).mockResolvedValue("QUJD");
    const { result: hook } = renderHook(() => useReadAloud());
    const guided = { flowInstanceId: RUN_ID, nodeId: "name" };
    await act(() => hook.current.toggle("name", "What is your name?", guided));
    expect(getQuestionSpeechAudio).toHaveBeenCalledWith(RUN_ID, "name", "What is your name?", "en-IN");
    expect(getSpeechAudio).not.toHaveBeenCalled();
    expect(Speech.speak).not.toHaveBeenCalled();
    act(() => audio().__players[0].__finish());
    await act(() => hook.current.toggle("name", "What is your name?", guided));
    expect(getQuestionSpeechAudio).toHaveBeenCalledTimes(1);
  });

  it("falls back to the phone voice when the server refuses", async () => {
    (getQuestionSpeechAudio as jest.Mock).mockRejectedValue(new Error("404"));
    const { result: hook } = renderHook(() => useReadAloud());
    await act(() => hook.current.toggle("name", "What is your name?", { flowInstanceId: RUN_ID, nodeId: "name" }));
    expect(Speech.speak).toHaveBeenCalled();
  });
});

describe("VoiceSettings screen", () => {
  it("saves a choice and plays a sample", async () => {
    (getVoiceSample as jest.Mock).mockResolvedValue("QUJD");
    const screen = render(<VoiceSettings />);
    await waitFor(() => screen.getByText("Kavya"));

    fireEvent.press(screen.getByText("Kavya"));
    await waitFor(() => expect(updateUserData).toHaveBeenCalledWith({ voice_preferences: { speaker: "kavya" } }));

    fireEvent.press(screen.getByText("Fast"));
    await waitFor(() => expect(updateUserData).toHaveBeenCalledWith({ voice_preferences: { pace: "fast" } }));

    await act(async () => {
      fireEvent.press(screen.getByLabelText("Play a sample of Pooja"));
    });
    expect(getVoiceSample).toHaveBeenCalledWith("pooja", "fast", "en-IN");
    expect(audio().__players).toHaveLength(1);
  });

  it("offers only the voices and speeds, with Simran first, and no voice type", async () => {
    const screen = render(<VoiceSettings />);
    await waitFor(() => screen.getByText("Simran"));
    expect(screen.getAllByRole("radio").map((r) => r.props.accessibilityState?.selected)).toEqual([
      true, false, false, false, false, false, false, true, false,
    ]);
    expect(screen.getByText("Rich & Mature")).toBeTruthy();
    expect(screen.getByText("Pleasant & Soothing")).toBeTruthy();
    expect(screen.queryByText("Priya")).toBeNull();
    expect(screen.getByText("Daily listening limit")).toBeTruthy();
    expect(screen.getByText(/about 25 new replies a day/)).toBeTruthy();
    expect(screen.queryByText("Shubh")).toBeNull();
    expect(screen.queryByText(/phone voice|natural voice/i)).toBeNull();
  });
});

describe("chat menu", () => {
  it("has a Read-aloud voice option", () => {
    const ChatDropdownMenu = require("../src/components/ChatDropdownMenu").default;
    const onOptionSelect = jest.fn();
    const onClose = jest.fn();
    const { SafeAreaProvider } = require("react-native-safe-area-context");
    const screen = render(
      <SafeAreaProvider initialMetrics={{ frame: { x: 0, y: 0, width: 400, height: 800 }, insets: { top: 0, left: 0, right: 0, bottom: 0 } }}>
        <ChatDropdownMenu visible onClose={onClose} onOptionSelect={onOptionSelect} />
      </SafeAreaProvider>,
    );
    fireEvent.press(screen.getByText("Read-aloud voice"));
    expect(onOptionSelect).toHaveBeenCalledWith("Voice");
    expect(onClose).toHaveBeenCalled();
  });
});
