import { AudioPlayer, createAudioPlayer, setAudioModeAsync } from 'expo-audio';
import * as FileSystem from 'expo-file-system/legacy';

/**
 * Plays the natural voice's MP3 (BUG-005). Audio is kept in the app's cache folder, so a
 * reply she plays again costs no network and no credits; the OS may clear it any time.
 */

const DIR = `${FileSystem.cacheDirectory ?? ''}voice/`;

const safe = (s: string) => s.replace(/[^A-Za-z0-9_-]/g, '_');

/** Where a reply's audio in this voice and speed is kept on the phone. */
export const audioPathFor = (key: string, speaker: string, pace: string) =>
  `${DIR}${safe(key)}-${safe(speaker)}-${safe(pace)}.mp3`;

/** The saved file, if this reply was already played in this voice. */
export const cachedAudio = async (path: string): Promise<string | null> => {
  try {
    const info = await FileSystem.getInfoAsync(path);
    return info.exists && (info as { size?: number }).size ? path : null;
  } catch {
    return null;
  }
};

/** Save base64 MP3 from the server and return its file path. */
export const saveAudio = async (path: string, base64: string): Promise<string> => {
  await FileSystem.makeDirectoryAsync(DIR, { intermediates: true }).catch(() => undefined);
  await FileSystem.writeAsStringAsync(path, base64, { encoding: FileSystem.EncodingType.Base64 });
  return path;
};

export interface PlaybackHandlers {
  onStart: () => void;
  onDone: () => void;
  onError: () => void;
}

let current: { player: AudioPlayer; done: () => void } | null = null;

/** Stop whatever is playing. Its onDone is not called: the caller already moved on. */
export const stopNaturalVoice = () => {
  const playing = current;
  current = null;
  if (!playing) return;
  try {
    playing.player.pause();
    playing.player.remove();
  } catch {
    // already released
  }
};

/**
 * Play a saved MP3. One at a time: starting a new one stops the last. The audio plays
 * through the speaker even in silent mode, like the phone voice does.
 */
export const playNaturalVoice = async (uri: string, handlers: PlaybackHandlers) => {
  stopNaturalVoice();
  try {
    // Leave the mic's record mode, which would play quietly through the earpiece on iOS.
    await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false });
  } catch {
    // play anyway
  }
  let started = false;
  let finished = false;
  const player = createAudioPlayer({ uri });
  const entry = {
    player,
    done: () => {
      if (finished) return;
      finished = true;
      if (current === entry) stopNaturalVoice();
      handlers.onDone();
    },
  };
  current = entry;
  player.addListener('playbackStatusUpdate', (status) => {
    if (current !== entry) return;
    if (!started && status.playing) {
      started = true;
      handlers.onStart();
    }
    if (status.didJustFinish) entry.done();
  });
  try {
    player.play();
  } catch {
    if (current === entry) stopNaturalVoice();
    handlers.onError();
  }
};
