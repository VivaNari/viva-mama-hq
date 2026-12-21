import AsyncStorage from '@react-native-async-storage/async-storage';

import { getUserData } from '../api/userData.api';
import { updateUserData } from '../api/updateuserData';
import { VoicePreferences, resolveVoicePreferences } from '../constants/voice';

const STORAGE_KEY = 'voice_preferences';

let memo: VoicePreferences | null = null;

/**
 * Her read-aloud choices (BUG-005): from memory, then this phone, then her account (a
 * reinstall or a new phone), else the defaults. Never throws: a voice must still play.
 */
export const loadVoicePreferences = async (): Promise<VoicePreferences> => {
  if (memo) return memo;
  try {
    const local = await AsyncStorage.getItem(STORAGE_KEY);
    if (local) {
      memo = resolveVoicePreferences(JSON.parse(local));
      return memo;
    }
  } catch {
    // fall through to the server
  }
  try {
    const resp = await getUserData();
    const server = resp?.data?.voice_preferences ?? resp?.voice_preferences;
    memo = resolveVoicePreferences(server);
    if (server) await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(memo));
  } catch {
    memo = resolveVoicePreferences(null);
  }
  return memo;
};

/**
 * Save a change on this phone at once (the next reply uses it), then on her account.
 * Throws if the account could not be updated; the change still applies on this phone.
 */
export const saveVoicePreferences = async (
  patch: Partial<VoicePreferences>,
): Promise<VoicePreferences> => {
  const next = resolveVoicePreferences({ ...(await loadVoicePreferences()), ...patch });
  memo = next;
  await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(next)).catch(() => undefined);
  await updateUserData({ voice_preferences: patch });
  return next;
};

/** Forget the cached choice, e.g. on sign-out, so the next account loads its own. */
export const clearVoicePreferences = async () => {
  memo = null;
  await AsyncStorage.removeItem(STORAGE_KEY).catch(() => undefined);
};
