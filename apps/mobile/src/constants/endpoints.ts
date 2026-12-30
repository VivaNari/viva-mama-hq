import { API_VERSION, BASE_API_URL as RN_BASE_API_URL } from "@env";
import i18n from "../i18n";

// Base URL is read from the environment (see .env.example); it falls back to a
// local backend for development. Do NOT hard-code deployment URLs in source.
export const BASE_API_URL = RN_BASE_API_URL || "http://localhost:4000";

export const API_VERSION_URL = `/api/${API_VERSION}`;
export const GUIDED_FLOW_START = "/api/v1/chat/checkin/start";
export const GUIDED_FLOW_ANSWER = "/api/v1/chat/checkin/answer";
/**
 * Generates the SSE chat session URL
 * Note: Token is passed as query param for SSE authentication
 */
export const CHAT_SESSION_URL = (
  flowSlug: string | null,
  token: string,
  flowType: string,
  resume = false,
): string => {
  // Don't log tokens in production
  if (__DEV__) {
    console.log("[Endpoints] Generating chat session URL for flow:", flowSlug);
  }
  // SSE streams bypass the axios interceptor, so append the active language
  // here to localize the streamed onboarding/guided-chat questions.
  // BUG-003: onboarding is preceded by the intro slides, so the server starts at the
  // first question instead of the intro message (which says the same as the slides).
  const skipIntro = flowType === "ONBOARDING" ? "&skipIntro=1" : "";
  // BUG-001: a reconnect to a chat that already has messages must not get the greeting again.
  const resumeFlag = resume ? "&resume=1" : "";
  return `${BASE_API_URL}${API_VERSION_URL}/chat-session/${flowSlug}?token=${token}&flowType=${flowType}&lang=${i18n.language}${skipIntro}${resumeFlag}`;
};

// Auth endpoints
export const API_GOOGLE_LOGIN = `${API_VERSION_URL}/auth/google`;
export const API_REQUEST_PHONE_OTP = `${API_VERSION_URL}/auth/send-otp`;
export const API_VERIFY_OTP = `${API_VERSION_URL}/auth/verify-otp`;

// Chat endpoints
export const CHAT_FLOW_ANSWER = `${API_VERSION_URL}/chat-flow/answer`;
/** A Devanagari copy of a Hinglish reply, for reading it aloud. */
export const CHAT_SPEECH_TEXT = `${API_VERSION_URL}/chat-flow/speech-text`;
/** A reply, or a voice sample, as audio in her natural voice (BUG-005). */
export const CHAT_SPEECH = `${API_VERSION_URL}/chat-flow/speech`;
/** The reply to a chatbot turn, for when the stream did not deliver it. */
export const CHAT_FLOW_REPLY = `${API_VERSION_URL}/chat-flow/reply`;
export const CHAT_ATTACHMENTS = `${API_VERSION_URL}/chat/attachments`;
export const CHAT_ATTACHMENTS_CONFIG = `${API_VERSION_URL}/chat/attachments/config`;
export const CHAT_ATTACHMENTS_CONSENT = `${API_VERSION_URL}/chat/attachments/consent`;
export const CHAT_ATTACHMENT_URL = (id: string) =>
  `${API_VERSION_URL}/chat/attachments/${id}/url`;
export const CHAT_ATTACHMENT = (id: string) => `${API_VERSION_URL}/chat/attachments/${id}`;
export const CHATBOT_MESSAGE_URL = `${API_VERSION_URL}/chatbot/message`;

// Health records: her saved scans, lab reports, prescriptions and MCH card, and the
// overall health summary built from them.
export const HEALTH_RECORDS = `${API_VERSION_URL}/health-records`;
export const HEALTH_RECORDS_CONFIG = `${API_VERSION_URL}/health-records/config`;
export const HEALTH_RECORDS_CONSENT = `${API_VERSION_URL}/health-records/consent`;
export const HEALTH_RECORDS_BULK_DELETE = `${API_VERSION_URL}/health-records/delete`;
export const HEALTH_RECORD = (id: string) => `${API_VERSION_URL}/health-records/${id}`;
export const HEALTH_RECORD_FILES = (id: string) => `${API_VERSION_URL}/health-records/${id}/files`;
export const HEALTH_RECORD_FILE = (id: string, fileId: string) =>
  `${API_VERSION_URL}/health-records/${id}/files/${fileId}`;
export const HEALTH_RECORD_FILE_URL = (id: string, fileId: string) =>
  `${API_VERSION_URL}/health-records/${id}/files/${fileId}/url`;
export const HEALTH_RECORD_SUBMIT = (id: string) => `${API_VERSION_URL}/health-records/${id}/submit`;
export const HEALTH_RECORD_RETRY = (id: string) => `${API_VERSION_URL}/health-records/${id}/retry`;
export const HEALTH_RECORD_CONFIRM = (id: string) => `${API_VERSION_URL}/health-records/${id}/confirm`;
export const HEALTH_SUMMARY = `${API_VERSION_URL}/health-records/summary`;
export const HEALTH_SUMMARY_LATEST = `${API_VERSION_URL}/health-records/summary/latest`;
export const HEALTH_SUMMARY_HISTORY = `${API_VERSION_URL}/health-records/summary/history`;
export const HEALTH_SUMMARY_BY_ID = (id: string) => `${API_VERSION_URL}/health-records/summary/${id}`;

// Subscription endpoints.
// These replace the payment endpoints below: the checkout route takes a planCode and
// derives the amount server-side, where the legacy /orders/create accepted a
// client-supplied `amount`.
export const SUBSCRIPTION_ME = `${API_VERSION_URL}/subscription/me`;
export const SUBSCRIPTION_PLANS = `${API_VERSION_URL}/subscription/plans`;
export const SUBSCRIPTION_TRIAL_START = `${API_VERSION_URL}/subscription/trial/start`;
export const SUBSCRIPTION_FREE_SELECT = `${API_VERSION_URL}/subscription/free/select`;
export const SUBSCRIPTION_CHECKOUT_CREATE = `${API_VERSION_URL}/subscription/checkout/create`;
export const SUBSCRIPTION_CHECKOUT_VERIFY = `${API_VERSION_URL}/subscription/checkout/verify`;
export const SUBSCRIPTION_CHECKOUT_RECONCILE = `${API_VERSION_URL}/subscription/checkout/reconcile`;
// Google Play rail. No create step pairs with this — the purchase happens inside Play
// and the server first learns of it when the token is posted here.
export const SUBSCRIPTION_PLAY_VERIFY = `${API_VERSION_URL}/subscription/play/verify`;
export const SUBSCRIPTION_CANCEL = `${API_VERSION_URL}/subscription/cancel`;

/**
 * Replaces `/user/map-expert-referral`, which the ReferralCode screen used to call with
 * the path — and the API version — hardcoded inline.
 */
export const REFERRAL_REDEEM = `${API_VERSION_URL}/referral/redeem`;

// Analytics
export const ANALYTICS_EVENTS = `${API_VERSION_URL}/analytics/events`;

// book consultation
export const RAZORPAY_BOOK_CONSULTATION_CREATE_ORDER = `${API_VERSION_URL}/consultation-orders/create`;
export const RAZORPAY_BOOK_CONSULTATION_VERIFY_ORDER = `${API_VERSION_URL}/consultation-orders/verify`;
// Books an expert with a subscription credit — no payment sheet, no amount.
export const BOOK_CONSULTATION_WITH_CREDIT = `${API_VERSION_URL}/consultations/book-with-credit`;

// Dashboard endpoints
export const RECENT_CHECKIN_DATA = `${API_VERSION_URL}/dashboard/viva-score`;
export const CHEKIN_HISTORY = `${API_VERSION_URL}/user/recommendations-formatted`;
// Hides the red-flag alert raised by a check-in. Scoped to that week's check-in:
// a later check-in raising a new concern shows its own alert.
export const DISMISS_EMERGENCY_ALERT = (id: string) =>
  `${API_VERSION_URL}/dashboard/emergency-alert/${id}/dismiss`;

// User endpoints
export const USER_DATA = `${API_VERSION_URL}/user`;
export const USER_CONTENTS = `${API_VERSION_URL}/contents`;
export const EXPERTS = `${API_VERSION_URL}/experts`;
export const USER_PRODUCTS = `${API_VERSION_URL}/products`;
export const USER_REQUEST_CALLBACK = `${API_VERSION_URL}/callback-request`;
export const USER_ACTIVE_CONSULTATIONS = `${API_VERSION_URL}/pending-consultations`;
// The whole booking history, stage-tagged for the Upcoming/Ongoing/Past tabs.
export const USER_CONSULTATION_HISTORY = `${API_VERSION_URL}/my-consultations`;
export const API_UPDATE_FCM_TOKEN = `${API_VERSION_URL}/user/update-fcm-token`;
export const SUBMIT_CONSULTATION_REVIEW = `${API_VERSION_URL}/consultation-review`;
// Names the consultant on the rating screen — a CONSULTATION_COMPLETED push carries
// only the consultation id, so the person being rated has to be looked up.
export const CONSULTATION_REVIEW_CONTEXT = (consultationId: string): string =>
  `${API_VERSION_URL}/consultations/${consultationId}/review-context`;
export const API_UPDATE_USER_DATA = `${API_VERSION_URL}/user/update-user-data`;
// Irreversible. Takes no id — the server deletes whoever the bearer token belongs to.
export const API_DELETE_ACCOUNT = `${API_VERSION_URL}/user/me`;

// Flow definitions (onboarding / check-in question catalog)
export const FLOW_DEFINITION_URL = (slug: string): string =>
  `${API_VERSION_URL}/flow-definition/${slug}`;

// Bookmark endpoints
export const ADD_AI_MESSAGE_BOOKMARK = `${API_VERSION_URL}/ai-message-bookmarks`;
export const GET_AI_MESSAGE_BOOKMARKS = `${API_VERSION_URL}/ai-message-bookmarks`;

// Play's AI-Generated Content policy requires a way to report offensive model output
// without leaving the app. Acts on the caller's token; the server refuses any message
// that is not theirs.
export const API_AI_MESSAGE_REPORT = `${API_VERSION_URL}/ai-message-reports`;

export const USER_CONTENT_URL = (articleId: string): string => {
  return `${API_VERSION_URL}/contents/${articleId}`;
};
export const USER_PRODUCT_URL = (productId: string): string => {
  return `${API_VERSION_URL}/products/${productId}`;
};
export const USER_EXPERT_URL = (expertId: string): string => {
  return `${API_VERSION_URL}/expert/${expertId}`;
};

//Support Endpoint

export const API_CREATE_SUPPORT = `${API_VERSION_URL}/support`;

// Mood log endpoints
export const API_MOOD_LOGS = `${API_VERSION_URL}/mood-logs`;

// The mother's own logs (Viva AI "Log something") and her medicine list.
export const API_MOTHER_LOGS = `${API_VERSION_URL}/mother-logs`;
export const API_MOTHER_LOGS_DAILY = `${API_VERSION_URL}/mother-logs/daily`;
export const API_MOTHER_LOGS_SCHEDULE = {
  anc: `${API_VERSION_URL}/mother-logs/anc-schedule`,
  pnc: `${API_VERSION_URL}/mother-logs/pnc-schedule`,
};
// The Journey tab's two delivery buttons.
export const API_LABOUR_STARTED = `${API_VERSION_URL}/user/labour-started`;
export const API_BABY_ARRIVED = `${API_VERSION_URL}/user/baby-arrived`;
export const API_MOTHER_MEDICINES = `${API_VERSION_URL}/mother-medicines`;
// Her reminders; the server pushes each one at its time of day.
export const API_MOTHER_REMINDERS = `${API_VERSION_URL}/mother-reminders`;
// Her Yes / No on a log Viva proposed in chat.
export const API_CHAT_LOG_CONFIRM = `${API_VERSION_URL}/chat/log-proposals/confirm`;

// Infant growth log endpoints. There is deliberately no endpoint for the WHO reference
// curves — the app carries @vivamama/growth-standards, so the chart draws offline.
export const API_GROWTH_LOGS = `${API_VERSION_URL}/growth-logs`;

// Infant diaper log endpoints. POST appends one change rather than replacing a day — this
// screen is tapped fast, and a whole-day write would drop entries when two taps overlap.
export const API_DIAPER_LOGS = `${API_VERSION_URL}/diaper-logs`;

// Infant milestone endpoints. Keyed on the milestone rather than the day — a milestone is
// reached once, and re-logging it corrects the date it carries.
export const API_MILESTONE_LOGS = `${API_VERSION_URL}/milestone-logs`;

// Infant vaccination endpoints. Keyed on the dose rather than the day, and rather than the
// sector — a dose is given once, and both schedules reach the ones they share by the same key.
export const API_VACCINATION_LOGS = `${API_VERSION_URL}/vaccination-logs`;

// Infant feeding endpoints. Day-keyed like the diaper log, with three entry kinds — milk
// feeds, solids and water — behind one POST discriminated on `kind`. `/settings` writes the
// child's own feeding method and solids start date rather than a log row.
export const API_FEEDING_LOGS = `${API_VERSION_URL}/feeding-logs`;
export const API_FEEDING_LOG_SETTINGS = `${API_VERSION_URL}/feeding-logs/settings`;

// The infant dashboard's wellbeing card. Summarises the five logs above across four
// domains; derived on read, so there is nothing to write here.
export const API_INFANT_WELLBEING = `${API_VERSION_URL}/dashboard/infant-wellbeing`;

// Child records. GET /user already returns the children embedded on the user, so there is
// deliberately no list call here — these are the two that change one.
export const API_CHILD = `${API_VERSION_URL}/child`;

// Viva Club Endpoints
const VIVA_CLUB_BASE = `${API_VERSION_URL}/viva-club`;
export const API_VIVA_CLUB_POSTS = `${VIVA_CLUB_BASE}/posts`;
export const API_VIVA_CLUB_CREATE_POST = `${VIVA_CLUB_BASE}/posts`;
export const API_VIVA_CLUB_POST_DETAILS = (id: string) =>
  `${VIVA_CLUB_BASE}/posts/${id}`;
export const API_VIVA_CLUB_ADD_COMMENT = (id: string) =>
  `${VIVA_CLUB_BASE}/posts/${id}/comments`;
export const API_VIVA_CLUB_TOGGLE_LIKE = (id: string) =>
  `${VIVA_CLUB_BASE}/posts/${id}/like`;

// Moderation — required by Play's UGC policy: report content, block users, and remove
// your own posts. All act on the caller's token; none take an actor id.
export const API_VIVA_CLUB_REPORT = `${VIVA_CLUB_BASE}/reports`;
export const API_VIVA_CLUB_DELETE_POST = (id: string) =>
  `${VIVA_CLUB_BASE}/posts/${id}`;
export const API_VIVA_CLUB_DELETE_COMMENT = (
  postId: string,
  commentId: string,
) => `${VIVA_CLUB_BASE}/posts/${postId}/comments/${commentId}`;
export const API_VIVA_CLUB_BLOCK_USER = (userId: string) =>
  `${VIVA_CLUB_BASE}/block/${userId}`;
export const API_VIVA_CLUB_GUIDELINES_STATUS = `${VIVA_CLUB_BASE}/guidelines/status`;
export const API_VIVA_CLUB_GUIDELINES_ACCEPT = `${VIVA_CLUB_BASE}/guidelines/accept`;
