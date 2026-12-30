import axios, { AxiosInstance } from "axios";
import { EUserCategory, IUser } from "../../types";
import env from "../../config/env";
import logger, { createModuleLogger } from "../../utils/logger";
import type { TChatbotAttachmentRef } from "../chat-system/chat-attachment.service";
import type { TAllowedContent } from "../contents/content-suggestion.service";

const log = createModuleLogger(logger, "llm-client");

export type TRecordSubjectPayload = {
    type: "mother" | "child";
    child_name?: string | null;
    child_age_text?: string | null;
};

export type TRecordAnalyzePayload = {
    user_id: string;
    record_id: string;
    category: string;
    scan_type?: string | null;
    subject: TRecordSubjectPayload;
    files: TChatbotAttachmentRef[];
    lang: "en" | "hi";
    /** She confirmed it is hers after a name mismatch: the name is not checked again. */
    name_confirmed?: boolean;
};

export type TRecordAnalyzeResult = {
    request_id: string;
    verdict: string;
    reason_code: string;
    document_type?: string | null;
    message?: string | null;
    title?: string | null;
    report_date?: string | null;
    analysis?: Record<string, unknown> | null;
    summary_markdown?: string | null;
    digest?: string | null;
    severity: "NONE" | "MEDIUM" | "HIGH";
    critical_matches: string[];
};

export type THealthSummaryPayload = {
    user_id: string;
    lang: "en" | "hi";
    records: {
        record_id: string;
        record_date: string;
        category: string;
        scan_type?: string | null;
        subject: TRecordSubjectPayload;
        title?: string | null;
        digest: string;
        severity: "NONE" | "MEDIUM" | "HIGH";
        critical_matches: string[];
        out_of_range: {
            name: string;
            value: string;
            unit?: string | null;
            reference_range?: string | null;
            status: string;
        }[];
    }[];
    vitals: {
        type: string;
        value: string;
        unit?: string | null;
        note?: string | null;
        date: string;
    }[];
    medicines: { name: string; dose?: string | null; frequency?: string | null }[];
    child_names: string[];
};

export type TContentDraftPayload = {
    content_id: string;
    title: string;
    text: string;
    video_urls: string[];
};

export type TContentDraftResult = {
    request_id: string;
    status: "DRAFTED" | "NEEDS_MANUAL";
    video_checked: boolean;
    profile?: {
        summary: string;
        one_liner: string;
        keywords_en: string[];
        keywords_hi: string[];
        example_questions: {
            text: string;
            language: "en" | "hi" | "hinglish";
            timestamp?: string | null;
        }[];
        suitable_for: EUserCategory[];
    } | null;
};

/**
 * Longer than the chatbot's own worst case, so its answer or error arrives before we
 * give up. For an attachment turn that is download + triage + analysis = 120 s (see
 * the attachment timeouts in the chatbot's settings.py); the app waits 180 s for the
 * reply. Without a timeout a hung chatbot pinned the turn forever.
 */
const CHAT_TIMEOUT_MS = 150_000;

/** Longer than the chatbot's 30 s limit on the same call, for the same reason. */
const SPEECH_TEXT_TIMEOUT_MS = 35_000;
/** A long reply is a few Sarvam requests made at once, each up to ~25 s. */
const SPEECH_AUDIO_TIMEOUT_MS = 40_000;

/** Longer than the chatbot's video attempt (120 s) plus its text fallback (45 s). */
const CONTENT_DRAFT_TIMEOUT_MS = 180_000;

/** One content embeds in about a second; a full reindex of ~100 in well under a minute. */
const CONTENT_REINDEX_TIMEOUT_MS = 120_000;

export type TContentReindexResult = { embedded: number; removed: number; approved: number };

class LLMService {
    private axiosInstance: AxiosInstance;

    constructor() {
        this.axiosInstance = axios.create({
            baseURL: env.LLM_SERVER_URL,
            timeout: CHAT_TIMEOUT_MS,
            headers: {
                "x-api-key": env.LLM_API_KEY,
            },
        });
    }

    sendUserQuery = async (
        user: IUser,
        message: string,
        sessionId: string,
        model: string,
        options: {
            attachments?: TChatbotAttachmentRef[];
            lang?: string | null;
            allowedContents?: TAllowedContent[];
            /** BUG-024: parts of her health history still empty. */
            historyMissing?: string[];
        } = {},
    ): Promise<Record<string, unknown>> => {
        const attachments = options.attachments ?? [];
        const allowedContents = options.allowedContents ?? [];
        const payload = {
            user_id: user._id.toString(),
            query: message || null,
            session_id: sessionId,
            model,
            ...(options.lang ? { lang: options.lang } : {}),
            ...(attachments.length ? { attachments } : {}),
            ...(allowedContents.length ? { allowed_contents: allowedContents } : {}),
            ...(options.historyMissing?.length ? { history_missing: options.historyMissing } : {}),
        };
        // Metadata only. What she asks a maternal-health assistant, and what it reads
        // off her reports, does not belong in logs.
        const startedAt = Date.now();
        const llmResponse = await this.axiosInstance.post("/v1/chat", payload);
        const data = llmResponse.data ?? {};
        log.info(
            {
                userId: payload.user_id,
                sessionId,
                attachments: attachments.length,
                allowedContents: allowedContents.length,
                intent: data.intent,
                requestId: data.request_id,
                latencyMs: Date.now() - startedAt,
                // The chatbot's own per-step milliseconds (mcp, rag, llm, …).
                timingMs: data.timing_ms ?? null,
            },
            "Chatbot answered",
        );
        return data;
    };

    /** Read one saved health record. Always a verdict, never an HTTP error, on success. */
    analyzeRecord = async (payload: TRecordAnalyzePayload): Promise<TRecordAnalyzeResult> => {
        const startedAt = Date.now();
        const { data } = await this.axiosInstance.post("/v1/records/analyze", payload);
        log.info(
            {
                userId: payload.user_id,
                recordId: payload.record_id,
                files: payload.files.length,
                verdict: data?.verdict,
                reasonCode: data?.reason_code,
                requestId: data?.request_id,
                latencyMs: Date.now() - startedAt,
            },
            "Record analysed",
        );
        return data;
    };

    /** Her overall health summary from the stored per-record summaries. */
    buildHealthSummary = async (
        payload: THealthSummaryPayload,
    ): Promise<{ content: Record<string, unknown>; share_text: string; request_id: string }> => {
        const startedAt = Date.now();
        const { data } = await this.axiosInstance.post("/v1/records/summary", payload);
        log.info(
            {
                userId: payload.user_id,
                records: payload.records.length,
                vitals: payload.vitals.length,
                requestId: data?.request_id,
                latencyMs: Date.now() - startedAt,
            },
            "Health summary built",
        );
        return data;
    };

    /**
     * Devanagari copy of a Hinglish reply, for the phone's Hindi voice. Metadata only in
     * logs: the text is what she was told about her health.
     */
    transliterateForSpeech = async (text: string, userId: string): Promise<string> => {
        const startedAt = Date.now();
        const { data } = await this.axiosInstance.post(
            "/v1/speech/transliterate",
            { text },
            { timeout: SPEECH_TEXT_TIMEOUT_MS },
        );
        log.info(
            {
                userId,
                chars: text.length,
                requestId: data?.request_id,
                latencyMs: Date.now() - startedAt,
            },
            "Reply transliterated for speech",
        );
        return data.text;
    };

    /**
     * MP3 of a reply (or a voice sample) in her natural voice, from the chatbot (BUG-005).
     * Throws on failure; err.response.status 429 means her daily allowance is used up.
     * Metadata only in logs: the text is what she was told about her health.
     */
    synthesizeSpeech = async (payload: {
        text?: string;
        sample?: boolean;
        language: "hi-IN" | "en-IN";
        voice: string;
        pace: string;
        userId: string;
    }): Promise<{ audioBase64: string; mimeType: string; cached: boolean }> => {
        const startedAt = Date.now();
        const { data } = await this.axiosInstance.post(
            "/v1/speech/synthesize",
            {
                text: payload.sample ? undefined : payload.text,
                sample: Boolean(payload.sample),
                language: payload.language,
                voice: payload.voice,
                pace: payload.pace,
                user_id: payload.userId,
            },
            { timeout: SPEECH_AUDIO_TIMEOUT_MS },
        );
        log.info(
            {
                userId: payload.userId,
                chars: payload.text?.length ?? 0,
                sample: Boolean(payload.sample),
                cached: data?.cached,
                requestId: data?.request_id,
                latencyMs: Date.now() - startedAt,
            },
            "Reply converted to speech",
        );
        return { audioBase64: data.audio_base64, mimeType: data.mime_type, cached: Boolean(data.cached) };
    };

    /** Draft a content item's search profile from its text and videos. */
    /**
     * Bring the chatbot's content vectors in line with this content's profile: embedded
     * when approved, removed otherwise. Without an id, every approved profile.
     */
    reindexContentVectors = async (contentId?: string): Promise<TContentReindexResult> => {
        const { data } = await this.axiosInstance.post(
            "/v1/contents/reindex",
            contentId ? { content_id: contentId } : {},
            { timeout: CONTENT_REINDEX_TIMEOUT_MS },
        );
        return data as TContentReindexResult;
    };

    draftContentProfile = async (payload: TContentDraftPayload): Promise<TContentDraftResult> => {
        const startedAt = Date.now();
        const { data } = await this.axiosInstance.post("/v1/contents/draft", payload, {
            timeout: CONTENT_DRAFT_TIMEOUT_MS,
        });
        log.info(
            {
                contentId: payload.content_id,
                videos: payload.video_urls.length,
                status: data?.status,
                videoChecked: data?.video_checked,
                requestId: data?.request_id,
                latencyMs: Date.now() - startedAt,
            },
            "Content profile drafted",
        );
        return data;
    };

    sendNameQuery = async (
        freeText: string,
    ): Promise<{ detected_name: string; has_name: boolean }> => {
        const llmResponse = await this.axiosInstance.post("/v1/chat/username", {
            response: freeText || "",
        });
        return llmResponse.data;
    };
}

export default LLMService;
