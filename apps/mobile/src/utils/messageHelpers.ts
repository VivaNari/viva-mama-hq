import { TFunction } from "i18next";
import {
  IChatMessage,
  IAiMessage,
  IOption,
  NodeType,
  InputMode,
} from "../types/chat.types";
import {
  ABHA_CARD_NODE_ID,
  ABHA_NUMBER_NODE_ID,
  CHILD_DOB_NODE_ID,
  DELIVERY_DATE_NODE_ID,
  DOB_NODE_ID,
  HEIGHT_NODE_ID,
  MAX_CHILD_AGE_YEARS,
  MEASUREMENT_NODE_BOUNDS,
  MIN_AGE_YEARS,
  NONE_OPTION_VALUES,
  SKIPPABLE_NODE_IDS,
  STILL_BIRTH_NODE_ID,
  WEIGHT_NODE_ID,
  normalizeAbhaNumber,
} from "../constants/chat";

/**
 * Type guard to check if a message is an AI message
 */
export const isAiMessage = (message: IChatMessage): message is IAiMessage => {
  return message.type === "ai";
};

/**
 * True for a message the server has saved (a 24-character database id). Bookmark and
 * flag only work on these: the greeting gets a random id and is never saved (BUG-002).
 */
export const isSavedMessageId = (id: string | undefined | null): boolean =>
  typeof id === "string" && /^[0-9a-f]{24}$/i.test(id);

/**
 * The chatbot session and conversation to continue: from the newest AI message that
 * carries each one. The greeting has neither, so after a reconnect (which shows the
 * greeting again) the newest AI message alone would start a new, empty session and
 * lose the mood check and the chat memory (BUG-001).
 */
export const latestChatbotIds = (
  messages: IChatMessage[],
): { sessionId?: string; conversationId?: string } => {
  let sessionId: string | undefined;
  let conversationId: string | undefined;
  for (let i = messages.length - 1; i >= 0 && !(sessionId && conversationId); i--) {
    const m = messages[i];
    if (!isAiMessage(m)) continue;
    if (!sessionId && m.sessionId) sessionId = m.sessionId;
    if (!conversationId && m.conversationId) conversationId = m.conversationId;
  }
  return { sessionId, conversationId };
};

/**
 * The greeting the server sends when the chat connects: not saved, so it has no session
 * and no database id. A copy that arrives on a reconnect is dropped (BUG-001).
 */
export const isConnectGreeting = (message: { id?: string | null; sessionId?: string | null }): boolean =>
  !message.sessionId && !isSavedMessageId(message.id);

export const isChatbotMessage = (message: IChatMessage): boolean => {
  return message.type === "ai" && message.flowInstanceId === "chatbot";
};

/**
 * Check if message expects text input
 */
export const isTextInputMessage = (message: IChatMessage): boolean => {
  return (
    isAiMessage(message) && message.nodeType === NodeType.QUESTION_FREE_TEXT
  );
};

/**
 * Check if message expects date input
 */
export const isDateInputMessage = (message: IAiMessage): boolean => {
  return isAiMessage(message) && message.nodeType === NodeType.QUESTION_DATE;
};

export const hasOptions = (message: IAiMessage): boolean => {
  return !!message.options && message.options.length > 0;
};

/**
 * Check if message expects multi-select input
 */
export const isMultiSelectMessage = (message: IChatMessage): boolean => {
  return isAiMessage(message) && message.nodeType === NodeType.QUESTION_MULTI;
};

/**
 * Check if message is the special delivery date node
 */
export const isDeliveryDateNode = (message: IChatMessage): boolean => {
  return isAiMessage(message) && message.id === DELIVERY_DATE_NODE_ID;
};

/**
 * Check if message is the date-of-birth node
 */
export const isDobNode = (message: IChatMessage): boolean => {
  return isAiMessage(message) && message.id === DOB_NODE_ID;
};

/**
 * Check if message is the CHILD's date-of-birth node.
 *
 * Distinct from isDobNode: that one is the mother's, and the two need opposite date
 * bounds. Sharing them capped the child picker at 18 years ago, which made it impossible
 * to enter a real birth date for a newborn.
 */
export const isChildDobNode = (message: IChatMessage): boolean => {
  return isAiMessage(message) && message.id === CHILD_DOB_NODE_ID;
};

/**
 * Check if message is one of the baby birth-measurement nodes.
 */
export const isMeasurementNode = (message: IChatMessage): boolean => {
  return isAiMessage(message) && !!MEASUREMENT_NODE_BOUNDS[message.id];
};

/**
 * Date bounds for whichever date question is on screen.
 *
 * The mother must be at least MIN_AGE_YEARS old; a child must have been born already and
 * be under MAX_CHILD_AGE_YEARS, since growth tracking stops at five.
 */
export const getDateBoundsForNode = (
  message: IChatMessage | undefined,
): { minimumDate?: Date; maximumDate: Date } => {
  if (message && isChildDobNode(message)) {
    const earliest = new Date();
    earliest.setFullYear(earliest.getFullYear() - MAX_CHILD_AGE_YEARS);
    return { minimumDate: earliest, maximumDate: new Date() };
  }

  return { maximumDate: getMaxDateOfBirth() };
};

const DAY_MS = 24 * 60 * 60 * 1000;
/** Naegele's rule: due date = last period + 280 days. */
const FULL_TERM_DAYS = 280;
/**
 * The earliest gestational age we accept: before about 2 weeks she cannot be pregnant
 * yet. Without this floor a last period entered as today (or a due date ~40 weeks out)
 * is stored as week 0, and Viva told the mother she was "0 weeks pregnant".
 */
const MIN_GESTATION_DAYS = 14;

const daysFromToday = (days: number): Date => {
  const d = new Date();
  d.setHours(0, 0, 0, 0);
  return new Date(d.getTime() + days * DAY_MS);
};

/**
 * Bounds for the pregnancy dates. Last period: within the last 40 weeks and at least
 * 2 weeks ago. Due (or delivery) date: no more than 38 weeks ahead; past dates stay
 * open, since the same question records a delivery that has already happened.
 */
export const getPregnancyDateBounds = () => ({
  lmp: {
    minimumDate: daysFromToday(-FULL_TERM_DAYS),
    maximumDate: daysFromToday(-MIN_GESTATION_DAYS),
  },
  dueDate: {
    minimumDate: undefined,
    maximumDate: daysFromToday(FULL_TERM_DAYS - MIN_GESTATION_DAYS),
  },
});

/** True when a picked date falls outside its bounds (native pickers can be bypassed). */
export const isOutsideBounds = (
  date: Date,
  bounds: { minimumDate?: Date; maximumDate?: Date },
): boolean => {
  const day = new Date(date);
  day.setHours(0, 0, 0, 0);
  return (
    (!!bounds.minimumDate && day < bounds.minimumDate) ||
    (!!bounds.maximumDate && day > bounds.maximumDate)
  );
};

/** Check if this free-text question is optional, and so gets a Skip chip. */
export const isSkippableNode = (message: IChatMessage | undefined): boolean =>
  !!message && isAiMessage(message) && SKIPPABLE_NODE_IDS.includes(message.id);

/**
 * Validate a typed birth measurement against the node's range.
 *
 * Returns null when the value is acceptable, otherwise a message to show the user. The
 * server drops out-of-range values silently, so catching them here is what turns a lost
 * answer into a correctable one.
 *
 * Takes `t` rather than returning a key, matching `getChildAgeLabel` and `formatChipDate`:
 * the caller renders this straight into the chat input, so handing it a key would only move
 * the same lookup one line away. The strings used to be English literals, which meant a
 * Hindi mother was asked the question in Hindi and corrected in English.
 */
export const validateMeasurement = (
  message: IChatMessage | undefined,
  raw: string,
  t: TFunction,
): string | null => {
  if (!message || !isAiMessage(message)) return null;

  if (message.id === ABHA_NUMBER_NODE_ID) {
    return normalizeAbhaNumber(raw) ? null : t("chat.abha.invalidNumber");
  }

  const bounds = MEASUREMENT_NODE_BOUNDS[message.id];
  if (!bounds) return null;

  const value = Number.parseFloat(raw.trim());
  if (!Number.isFinite(value)) {
    return t("infant.editChild.notANumber");
  }

  // A count has no unit, and has to be a whole number.
  if (!bounds.unit) {
    return Number.isInteger(value) && value >= bounds.min && value <= bounds.max
      ? null
      : t("chat.countOutOfRange", { min: bounds.min, max: bounds.max });
  }

  if (value < bounds.min || value > bounds.max) {
    return t("chat.measurementOutOfRange", {
      min: bounds.min,
      max: bounds.max,
      unit: bounds.unit,
    });
  }

  return null;
};

/**
 * Check if message is the special stillbirth support node (grief-sensitive
 * terminal message that offers expert/AI support buttons).
 */
export const isStillBirthNode = (message: IChatMessage): boolean => {
  return isAiMessage(message) && message.id === STILL_BIRTH_NODE_ID;
};

/**
 * Latest date of birth allowed for a user to be at least MIN_AGE_YEARS old today.
 */
export const getMaxDateOfBirth = (minAgeYears = MIN_AGE_YEARS): Date => {
  const date = new Date();
  date.setFullYear(date.getFullYear() - minAgeYears);
  return date;
};

/**
 * Determine the input mode based on the last message
 */
export const determineInputMode = (
  lastMessage: IChatMessage | undefined,
  isLoading: boolean,
  isAnimating: boolean,
): InputMode => {
  if (!lastMessage || isLoading || isAnimating) {
    return "none";
  }

  if (!isAiMessage(lastMessage)) {
    return "none";
  }

  if (isDeliveryDateNode(lastMessage)) {
    return "deliveryDate";
  }

  // Before the generic text branch: measurements are free-text nodes, so the plain
  // handler would claim them and hand the user an alphabetic keyboard.
  if (isMeasurementNode(lastMessage) || lastMessage.id === ABHA_NUMBER_NODE_ID) {
    return "number";
  }

  if (lastMessage.id === WEIGHT_NODE_ID) return "weight";
  if (lastMessage.id === HEIGHT_NODE_ID) return "height";
  if (lastMessage.id === ABHA_CARD_NODE_ID) return "abhaCard";

  if (
    isTextInputMessage(lastMessage) &&
    !hasOptions(lastMessage) &&
    !isDateInputMessage(lastMessage)
  ) {
    return "text";
  }

  if (isDateInputMessage(lastMessage)) {
    return "date";
  }

  if (isMultiSelectMessage(lastMessage)) {
    return "multiSelect";
  }

  return "none";
};

/**
 * Check if an option is a "none" type option
 */
export const isNoneOption = (option: IOption): boolean => {
  return NONE_OPTION_VALUES.includes(
    option.value as (typeof NONE_OPTION_VALUES)[number],
  );
};

/**
 * Handle multi-option toggle logic
 * Returns the new set of selected options
 */
export const toggleMultiOption = (
  currentSelected: Set<string>,
  option: IOption,
  allOptions: IOption[],
): Set<string> => {
  const newSet = new Set(currentSelected);
  const isNone = isNoneOption(option);

  // Find the none option in current selections
  const noneOption = allOptions.find(opt => isNoneOption(opt));

  if (isNone) {
    if (newSet.has(option.id)) {
      // Deselect none option
      newSet.delete(option.id);
    } else {
      // Select none option, clear all others
      newSet.clear();
      newSet.add(option.id);
    }
  } else {
    // If clicking any other option, remove "None" if selected
    if (noneOption && newSet.has(noneOption.id)) {
      newSet.delete(noneOption.id);
    }

    // Toggle the current option
    if (newSet.has(option.id)) {
      newSet.delete(option.id);
    } else {
      newSet.add(option.id);
    }
  }

  return newSet;
};

/**
 * Format date for API submission
 */
export const formatDateForApi = (date: Date): string => {
  return date.toISOString().split("T")[0];
};

/**
 * Get selected options from a set of IDs
 */
export const getSelectedOptions = (
  selectedIds: Set<string>,
  options: IOption[],
): IOption[] => {
  return options.filter(opt => selectedIds.has(opt.id));
};

/**
 * Extract labels from selected options
 */
export const getSelectedLabels = (
  selectedIds: Set<string>,
  options: IOption[],
): string => {
  return getSelectedOptions(selectedIds, options)
    .map(opt => opt.label)
    .join(", ");
};

/**
 * Extract scores from selected options.
 *
 * NOTE: a score is a clinical weight, NOT an identifier — several options in a
 * node routinely share one. Never use scores to tell the server which option was
 * picked; use `getSelectedValues` for that.
 */
export const getSelectedScores = (
  selectedIds: Set<string>,
  options: IOption[],
): number[] => {
  return getSelectedOptions(selectedIds, options).map(opt => opt.score);
};

/**
 * Extract the `value` tokens of the selected options — the identity the server
 * resolves answers by. Unique within a node, unlike `score`.
 */
export const getSelectedValues = (
  selectedIds: Set<string>,
  options: IOption[],
): string[] => {
  return getSelectedOptions(selectedIds, options).map(opt => opt.value);
};

// ---------------------------------------------------------------------------
// Voice: read-aloud and speech input
// ---------------------------------------------------------------------------

/** BCP-47 tags the voice features use. Indian English, not en-US, so names and
 *  units are pronounced the way she would say them. */
export type SpeechLang = 'hi-IN' | 'en-IN';

const DEVANAGARI_RE = /[ऀ-ॿ]/;

/**
 * Which voice should read this text. Decided from the text itself rather than the
 * app language: a reply may be in Hindi while the app is in English, or the reverse.
 */
export const detectSpeechLang = (text: string): SpeechLang =>
  DEVANAGARI_RE.test(text) ? 'hi-IN' : 'en-IN';

// Common Hindi words that are not also English words. "main", "to", "din" and "agar"
// are left out on purpose: each reads as ordinary English in a health answer.
const HINGLISH_MARKERS = new Set([
  'aap', 'aapka', 'aapke', 'aapki', 'aapko', 'aapne', 'abhi', 'apna', 'apne', 'apni',
  'aur', 'bahut', 'chahiye', 'haan', 'hai', 'hain', 'hoga', 'hogi', 'hota', 'hoti',
  'hote', 'jaise', 'kaise', 'kar', 'kare', 'karein', 'karen', 'karna', 'karte', 'karti',
  'kya', 'kyun', 'kyunki', 'lekin', 'liye', 'mein', 'mujhe', 'nahi', 'nahin', 'raha',
  'rahe', 'rahi', 'sakta', 'sakte', 'sakti', 'theek', 'thoda', 'toh', 'yeh', 'zaroor',
]);

/**
 * Whether a reply is Hindi written in English letters. Two different markers, so that
 * one name or borrowed word in an English reply doesn't send it for conversion.
 */
export const isLikelyHinglish = (text: string): boolean => {
  if (DEVANAGARI_RE.test(text)) return false;
  const words = text.toLowerCase().match(/[a-z]+/g) ?? [];
  const found = new Set(words.filter((word) => HINGLISH_MARKERS.has(word)));
  return found.size >= 2;
};

/**
 * The Indian English voice to read English replies with, if the phone has one. Prefers
 * the engine's default for the language ("en-IN-language" on Google's engine), so the
 * choice doesn't depend on list order. After that a stored voice, which starts faster and
 * works offline, comes before a network one.
 */
export const pickIndianEnglishVoice = (
  voices: ReadonlyArray<{ identifier: string; language: string }>,
): string | undefined => {
  const rank = (identifier: string) => {
    if (identifier.endsWith('-language')) return 0;
    if (identifier.endsWith('-local')) return 1;
    return identifier.endsWith('-network') ? 3 : 2;
  };
  return voices
    .filter((voice) => voice.language?.toLowerCase().replace('_', '-') === 'en-in')
    .map((voice) => voice.identifier)
    .sort((a, b) => rank(a) - rank(b))[0];
};

/** The language the mic listens in: the app's language, as the replies are. */
export const speechLangForAppLanguage = (appLanguage: string | undefined): SpeechLang =>
  appLanguage?.startsWith('hi') ? 'hi-IN' : 'en-IN';

// Pictographs, dingbats, variation selectors and joiners. A voice reads an emoji's
// name aloud ("smiling face with heart eyes"), which is noise in a health answer.
// Explicit ranges rather than \p{Extended_Pictographic}, which not every Hermes build
// accepts.
const EMOJI_RE =
  /[\u{1F000}-\u{1FAFF}\u{2300}-\u{23FF}\u{2600}-\u{27BF}\u{2B00}-\u{2BFF}\u{1F1E6}-\u{1F1FF}\u{FE0F}\u{200D}\u{20E3}]/gu;

// ── Tracker 11.1: speak, don't read out the layout (App & voice issues row 4) ──

/** A heading-like line that still has to be heard: where to go, whom to call. */
const MUST_SAY_RE =
  /see a doctor|doctor (?:now|today)|hospital|\b(?:108|112|181|14416)\b|डॉक्टर को दिखा|अस्पताल/i;
const HEADING_RE = /^\s{0,3}#{1,6}\s+.*$/;
/** A line that is only bold text, like "**What to do next**" or "**Dosage:**". */
const BOLD_ONLY_RE = /^\s*(?:(?:[*+-]|\d+[.)])\s+)?(?:\*\*|__)([^*_\n]+?)(?:\*\*|__)\s*[:：]?\s*$/;
/** "- **Label:** text" or "**Label**: text" at the start of a line. */
const LABEL_RE =
  /^(\s*(?:[*+-]|\d+[.)])\s+)?(?:\*\*|__)([^*_\n]{1,48}?)\s*([:：])?\s*(?:\*\*|__)\s*([:：])?\s*(\S.*)$/;

/** A whole line in italics: the disclaimer under a report. */
const ITALIC_ONLY_RE = /^\s*_[^_\n]{20,}_\s*$/;
/** The line under every safety banner (app.escalation.policy BANNER_TAILS). */
const FINE_PRINT = [
  'This assistant shares wellness information only and does not provide diagnosis.',
  'यह सहायक केवल सामान्य स्वास्थ्य जानकारी देता है और निदान नहीं करता।',
];

const labelWords = (label: string) =>
  label
    .toLowerCase()
    .split(/[^\p{L}\p{M}]+/u)
    .filter((w) => w.length >= 4); // skips "aur", "and", "की": they prove nothing

/**
 * Is the label already said by the sentence after it ("Re-measure: measure it again")?
 * Every longer word of the label must be there; one word is not enough
 * ("Calcium aur Vitamin D: inki kami se..." keeps its label).
 */
const labelIsSaid = (label: string, rest: string) => {
  const words = labelWords(label);
  const lower = rest.toLowerCase();
  return words.length > 0 && words.every((w) => lower.includes(w.slice(0, Math.min(5, w.length))));
};

/**
 * The layout of a written reply, as speech: headings are not read out; a bullet's bold
 * label is dropped when its sentence already says it, otherwise it becomes a short
 * pause ("Weight, at birth..."). A value keeps its name ("Haemoglobin, 9.6 g/dL").
 * Lines that say where to go or whom to call are always kept.
 */
export const withoutLayoutLabels = (markdown: string): string =>
  markdown
    .split('\n')
    .map((raw) => {
      // An emoji before a label ("🍼 **Feeding:**") would hide the label.
      const line = raw.replace(EMOJI_RE, '').replace(/^(\s*(?:[*+-]|\d+[.)])\s+)\s+/, '$1');
      // The fine print stays on screen; read out every time, it is noise.
      if (ITALIC_ONLY_RE.test(line) || FINE_PRINT.some((s) => line.trim() === s)) return '';
      if (HEADING_RE.test(line)) return MUST_SAY_RE.test(line) ? line : '';
      const boldOnly = line.match(BOLD_ONLY_RE);
      if (boldOnly) return MUST_SAY_RE.test(boldOnly[1]) ? line : '';
      const labelled = line.match(LABEL_RE);
      // Only "Label:" with a colon: "**Rest** well" is ordinary bold, read as it is.
      if (labelled && (labelled[3] || labelled[4])) {
        const [, bullet = '', label, , , rest] = labelled;
        if (/^\d/.test(rest) || !labelIsSaid(label, rest)) return `${bullet}${label.trim()}, ${rest}`;
        return `${bullet}${rest}`;
      }
      return line;
    })
    .join('\n');

/**
 * Turn a Markdown reply into text a voice can read: without this the speech engine
 * says "asterisk asterisk" for bold and reads URLs out character by character.
 * Headings and bullet labels are not read out (withoutLayoutLabels).
 */
export const toSpeakableText = (markdown: string): string =>
  withoutLayoutLabels(markdown)
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/`([^`]*)`/g, '$1')
    .replace(/!\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/https?:\/\/\S+/g, ' ')
    .replace(/^\s{0,3}#{1,6}\s+/gm, '')
    .replace(/^\s*>\s?/gm, '')
    .replace(/^\s*(?:[*+-]|\d+[.)])\s+/gm, '')
    .replace(/(\*\*|__)(.+?)\1/g, '$2')
    .replace(/(\*|_)(\S(?:.*?\S)?)\1/g, '$2')
    .replace(EMOJI_RE, '')
    // A line break is a pause; end the line as a sentence if it doesn't already.
    .replace(/([^.!?।:;,\s])\s*\n+/g, '$1. ')
    .replace(/\s*\n+\s*/g, ' ')
    .replace(/[ \t]{2,}/g, ' ')
    .trim();

/**
 * A reply as plain text to paste elsewhere (WhatsApp, notes): everything on screen
 * stays, in the same order; only the Markdown symbols go.
 */
export const toCopyText = (markdown: string): string =>
  markdown
    .replace(/\r\n/g, '\n')
    .replace(/\[([^\]]+)\]\((https?:[^)]*)\)/g, '$1 ($2)')
    .replace(/^\s{0,3}#{1,6}\s+/gm, '')
    .replace(/^([ \t]*)[*+-][ \t]+/gm, '$1• ')
    .replace(/\*\*([^*\n]+)\*\*/g, '$1')
    .replace(/\*([^*\s](?:[^*\n]*[^*\s])?)\*/g, '$1')
    .replace(/^([ \t]*)_([^\n]+)_[ \t]*$/gm, '$1$2')
    .replace(/[ \t]+$/gm, '')
    .replace(/\n{3,}/g, '\n\n')
    .trim();

// ── Tracker 11.2 / 11.3: numbers, units and words a voice gets wrong ──

/** "1-2" between plain numbers (not part of a date like 06-12-2026, or a phone number). */
const RANGE_RE = /(?<![\d./-])(\d+(?:\.\d+)?)\s*[-–—]\s*(\d+(?:\.\d+)?)(?![\d./-])/g;
/** Blood pressure, "140/90": a voice reads it as a fraction or a date. */
const BP_RE = /(?<![\d./])(\d{2,3})\s*\/\s*(\d{2,3})(?![\d./])/g;

const SPOKEN: Record<SpeechLang, { to: string; over: string; words: [RegExp, string][] }> = {
  'en-IN': {
    to: 'to',
    over: 'over',
    words: [
      [/\bg\s*\/\s*dl\b/gi, 'grams per decilitre'],
      [/\bmg\s*\/\s*dl\b/gi, 'milligrams per decilitre'],
      [/\bmiu\s*\/\s*l\b/gi, 'units'],
      [/\s*\bmm\s*hg\b/gi, ''],
      [/°\s*F\b/g, ' degrees Fahrenheit'],
      [/°\s*C\b/g, ' degrees Celsius'],
      [/(\d)\s*%/g, '$1 percent'],
      [/(\d)\s*kgs?\b/gi, '$1 kilos'],
      [/(\d)\s*ml\b/gi, '$1 millilitres'],
      [/(\d)\s*cm\b/gi, '$1 centimetres'],
      [/\be\.g\./gi, 'for example'],
      [/\bi\.e\./gi, 'that is'],
      [/\bHb\b/g, 'haemoglobin'],
      [/\bIFA\b/g, 'I F A'],
      [/\bANM\b/g, 'A N M'],
      [/\bPHC\b/g, 'P H C'],
      [/\bORS\b/g, 'O R S'],
      [/\bTSH\b/g, 'T S H'],
      [/\bpost-?partum\b/gi, 'post-partum'],
    ],
  },
  'hi-IN': {
    to: 'से',
    over: 'बटा',
    words: [
      [/\bg\s*\/\s*dl\b/gi, 'ग्राम प्रति डेसीलीटर'],
      [/\bmg\s*\/\s*dl\b/gi, 'मिलीग्राम प्रति डेसीलीटर'],
      [/\bmiu\s*\/\s*l\b/gi, 'यूनिट'],
      [/\s*\bmm\s*hg\b/gi, ''],
      [/°\s*F\b/g, ' डिग्री फ़ारेनहाइट'],
      [/°\s*C\b/g, ' डिग्री सेल्सियस'],
      [/(\d)\s*%/g, '$1 प्रतिशत'],
      [/(\d)\s*(?:kgs?\b|किग्रा)/gi, '$1 किलो'],
      [/(\d)\s*ml\b/gi, '$1 मिलीलीटर'],
      [/(\d)\s*cm\b/gi, '$1 सेंटीमीटर'],
      [/\bpost-?partum\b|पोस्ट-?पार्टम/gi, 'प्रसव के बाद'],
      [/\bHb\b/g, 'हीमोग्लोबिन'],
      [/\bIFA\b/g, 'आई एफ ए'],
      [/\bANM\b/g, 'ए एन एम'],
      [/\bASHA\b/g, 'आशा'],
      [/\bPHC\b/g, 'पी एच सी'],
      [/\bORS\b/g, 'ओ आर एस'],
      [/\bTSH\b/g, 'टी एस एच'],
      [/\bBP\b/g, 'बी पी'],
    ],
  },
};

/**
 * Numbers, units and short forms as she would say them, for the voice only:
 * "1-2 घंटे" → "1 से 2 घंटे" (not "1/2" or a date), "140/90" → "140 बटा 90",
 * "9.6 g/dL" → "9.6 ग्राम प्रति डेसीलीटर", "postpartum" → "प्रसव के बाद".
 */
export const withSpokenNumbers = (text: string, language: SpeechLang): string => {
  const s = SPOKEN[language] ?? SPOKEN['en-IN'];
  let out = text
    .replace(RANGE_RE, `$1 ${s.to} $2`)
    .replace(BP_RE, `$1 ${s.over} $2`);
  for (const [re, said] of s.words) out = out.replace(re, said);
  return out.replace(/[ \t]{2,}/g, ' ');
};

/**
 * Spell our name the way it should sound, because a phone's English voice otherwise says
 * "Vai-va". For the voice only: the chat keeps showing what Viva wrote.
 */
export const withBrandPronunciation = (text: string, language: SpeechLang): string => {
  const [viva, mama] = language === 'hi-IN' ? ['वीवा', 'मामा'] : ['Veeva', 'mama'];
  return text
    .replace(/\bviva[\s-]*mama\b/gi, `${viva}${mama}`)
    .replace(/\bviva\b/gi, viva);
};

/**
 * Titles before a name, said in full (BUG-005: "Miss Pooja" was read as "mes Pooja",
 * "Dr." as "D R"). For the voice only.
 */
export const withSpokenTitles = (text: string, language: SpeechLang): string =>
  language === 'hi-IN'
    ? text
        .replace(/(?:\bDr\.?|डॉ\.)\s*(?=\S)/g, 'डॉक्टर ')
        .replace(/\b(?:Ms|Miss)\.?\s+(?=\S)/g, 'मिस ')
        .replace(/\bMrs\.?\s+(?=\S)/g, 'मिसेज़ ')
    : text
        .replace(/\bDr\.?\s+(?=[A-Z])/g, 'Doctor ')
        .replace(/\bMs\.?\s+(?=[A-Z])/g, 'Miss ')
        .replace(/\bMrs\.?\s+(?=[A-Z])/g, 'Missus ');

/**
 * Split long text into sentence-sized pieces no longer than `maxLength`.
 * Speech engines cap a single utterance (Android at ~4000 chars); splitting on
 * sentence ends (including the Hindi danda, ।) keeps the pauses natural.
 */
export const chunkForSpeech = (text: string, maxLength: number): string[] => {
  if (text.length <= maxLength) return text ? [text] : [];
  const sentences = text.match(/[^.!?।]+[.!?।]*\s*/g) ?? [text];
  const chunks: string[] = [];
  let current = '';
  for (const sentence of sentences) {
    if ((current + sentence).length > maxLength && current) {
      chunks.push(current.trim());
      current = '';
    }
    if (sentence.length > maxLength) {
      // One enormous "sentence": fall back to hard slices.
      for (let i = 0; i < sentence.length; i += maxLength) {
        chunks.push(sentence.slice(i, i + maxLength).trim());
      }
      continue;
    }
    current += sentence;
  }
  if (current.trim()) chunks.push(current.trim());
  return chunks.filter(Boolean);
};
