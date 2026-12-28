import { ObjectId, Schema } from "mongoose";
import { IUser } from "./user.types";
import { Request, Response } from "express";

export enum ChatModeEnum {
    MIXED = "MIXED",
    AI_ONLY = "AI_ONLY",
    GUIDED_ONLY = "GUIDED_ONLY",
}

export type ChatMode = ChatModeEnum.MIXED | ChatModeEnum.AI_ONLY | ChatModeEnum.GUIDED_ONLY;

export type Rating = 1 | 2 | 3 | 4 | 5;

export type Channel = "App";

export interface IConversation {
    _id: Schema.Types.ObjectId;
    userId: string;
    title: string;
    chatMode: ChatMode;
    lastMessageAt: Date;
    meta: {
        channel: Channel;
        tags: string[];
    };
    rating: Rating;
    createdAt: Date;
    updatedAt: Date;
}

export enum MessageRoleEnum {
    USER = "USER",
    ASSITANT = "ASSISTANT",
}

export enum MessageTypeEnum {
    AI = "AI",
    GUIDED = "GUIDED",
    SYSTEM = "SYSTEM",
}
export enum AttachmentTypeEnum {
    IMAGE = "IMAGE",
    PDF = "PDF",
    AUDIO = "AUDIO",
}
export enum ProviderEnum {
    OPENAI = "OPENAI",
    GROQ = "GROQ",
    LOCAL = "LOCAL",
}
export type MessageRole = MessageRoleEnum.USER | MessageRoleEnum.ASSITANT;
export type MessageType = MessageTypeEnum.AI | MessageTypeEnum.GUIDED | MessageTypeEnum.SYSTEM;
export type AttachmentType =
    | AttachmentTypeEnum.AUDIO
    | AttachmentTypeEnum.IMAGE
    | AttachmentTypeEnum.PDF;
export type Provider = ProviderEnum.OPENAI | ProviderEnum.LOCAL | ProviderEnum.GROQ;

/** Attachment metadata as kept on a message. Never a URL; see chat_attachments. */
export interface IMessageAttachment {
    attachmentId: Schema.Types.ObjectId | string;
    kind: AttachmentType;
    mimeType: string;
    sizeBytes?: number | null;
    width?: number | null;
    height?: number | null;
    pageCount?: number | null;
    originalName?: string | null;
}

/** What the chatbot decided about an attachment turn. Never describes the content. */
export interface IAttachmentVerdict {
    verdict: string;
    category?: string | null;
    subject?: string | null;
    reasonCode?: string | null;
}

export interface IMessage {
    _id: Schema.Types.ObjectId;
    conversationId: Schema.Types.ObjectId;
    userId: string;
    role: MessageRole;
    type: MessageType;
    text: string;
    rich: any;
    attachments: IMessageAttachment[] | null;
    clientMessageId?: string | null;
    replyTo?: string | null;
    quotaRefunded?: boolean;
    sessionId?: string | null;
    errorCode?: string | null;
    attachmentVerdict?: IAttachmentVerdict | null;
    ai: {
        promptId: string;
        provider: Provider;
        model: string;
        ragUsed: boolean;
        citations: Array<{ title: string; url?: string }>;
        tokens: { prompt: number; completion: number };
        latencyMs?: number;
    } | null;
    guided: {
        flowInstanceId: Schema.Types.ObjectId;
        nodeId: string;
        optionKey: string;
    } | null;
    suggestedExperts?: ISuggestedExpert[];
    suggestedContents?: ISuggestedContent[];
    /** Show "Request a call with a VivaMama counsellor" under this answer. */
    suggestCounsellor?: boolean;
    /** BUG-024: show "Add your health details" under this answer. */
    suggestHistory?: boolean;
    pendingLogs?: IPendingLog[];
    createdAt: Date;
    updatedAt: Date;
}

/**
 * An expert the AI named in its answer, resolved to a real, visible expert so the
 * app can deep-link straight to their details screen.
 */
export interface ISuggestedExpert {
    expertId: Schema.Types.ObjectId | string;
    name: string;
    speciality?: string;
}

/**
 * An article or video the AI suggested under its answer, already checked against what
 * this user may be shown. `locked` is her entitlement when the answer was given: the
 * app shows a lock badge and opens the paywall instead of the article.
 */
export interface ISuggestedContent {
    contentId: Schema.Types.ObjectId | string;
    title: string;
    featuredImage?: string;
    locked: boolean;
    hasVideo: boolean;
    /** BUG-030: the video the app plays under the card. Only on unlocked cards. */
    videoUrl?: string;
}

/**
 * A log Viva read out of her message ("today my bp is 118/80"), waiting for her to
 * confirm it. Already validated; saved to mother_logs only when she taps Yes.
 *
 * `needs_medicine`: she said she took a medicine that is not on her list, so there
 * is nothing to mark taken; the card offers to open her medicines instead.
 */
export type TPendingLogStatus = "pending" | "saved" | "dismissed" | "needs_medicine";

export interface IPendingLog {
    _id: Schema.Types.ObjectId | string;
    logType: string;
    fields: Record<string, any>;
    /** water / kicks: add to today's total, or set it. */
    mode?: "add" | "set" | null;
    /** medicine_dose: the item on her list it matched. */
    medicineId?: Schema.Types.ObjectId | string | null;
    /** medicine_dose: how to name it on the card (her list's preset key or name). */
    medicineRef?: { presetKey?: string; name?: string } | null;
    /** Baby logs (BUG-016): which of her children it is saved to. */
    childId?: Schema.Types.ObjectId | string | null;
    status: TPendingLogStatus;
    savedLogId?: Schema.Types.ObjectId | string | null;
}

export enum FlowDefinitionStatusEnum {
    DRAFT = "DRAFT",
    PUBLISHED = "PUBLISHED",
    ARCHIVED = "ARCHIVED",
}
export type FlowDefinitionStatus =
    | FlowDefinitionStatusEnum.ARCHIVED
    | FlowDefinitionStatusEnum.DRAFT
    | FlowDefinitionStatusEnum.PUBLISHED;

export enum FlowNodeEnum {
    QUESTION_SINGLE = "QUESTION_SINGLE",
    QUESTION_MULTI = "QUESTION_MULTI",
    QUESTION_FREE_TEXT = "QUESTION_FREE_TEXT",
    QUESTION_DATE = "QUESTION_DATE",
    INFO = "INFO",
    BRANCH = "BRANCH",
    CALC = "CALC",
    END = "END",
}

export type FlowNodeType =
    | FlowNodeEnum.QUESTION_SINGLE
    | FlowNodeEnum.QUESTION_MULTI
    | FlowNodeEnum.INFO
    | FlowNodeEnum.BRANCH
    | FlowNodeEnum.CALC
    | FlowNodeEnum.END
    | FlowNodeEnum.QUESTION_FREE_TEXT
    | FlowNodeEnum.QUESTION_DATE;

export interface IFlowNode {
    id: string;
    categoryId: Schema.Types.ObjectId;
    /**
     * Always the English name. Who sees a question is decided by matching this against
     * English lists (NP_WOMEN_INDICATORS, isOnboardingNodeUnlocked, …), so it is never
     * translated. Show `indicatorLabel` to people instead.
     */
    indicator: string;
    /** The indicator in the served language, set by localizeFlowDefinition. For display only. */
    indicatorLabel?: string;
    nodeType: FlowNodeType;
    text: string | null;
    educationalMessage: string;
    whyThisMatters: string;
    validWeekStart: number | null;
    validWeekEnd: number | null;
    options: Array<{
        label: string;
        value: any;
        score: number | null;
    }>;
    branch: Array<{
        when: { var: string; op: "eq" | "gt" | "lt" | "in"; val: any };
        goTo: string;
    }> | null;
    calc: Array<{ set: string; expr: string }> | null;
    next: string | null;
}

export interface IFlowNodeCategory {
    categoryName: string;
}

export interface INotificationTemplates {
    notificationType:
        | FlowInstanceStateEnum.ABORTED
        | FlowInstanceStateEnum.REMIND_ME_LATER
        | "NEW_FLOW_INSTANCE";
    title: string;
    body: string;
}

// ============================================
// i18n
// ============================================

export enum FlowLanguageEnum {
    EN = "en",
    HI = "hi",
}

export type FlowLanguage = FlowLanguageEnum.EN | FlowLanguageEnum.HI;

export const DEFAULT_FLOW_LANGUAGE: FlowLanguage = FlowLanguageEnum.EN;

/**
 * Translation bundle for a single non-default language.
 * Keyed by stable identifiers (nodeId, option.value, outcome.key,
 * notification type) — NEVER by array index — so structure can evolve
 * without invalidating translations. Any field may be omitted, in which
 * case the base (English) value is served.
 */
export interface IFlowTranslationBundle {
    name?: string;
    notificationTemplates?: Record<string, { title?: string; body?: string }>;
    nodes?: Record<
        string,
        {
            text?: string;
            educationalMessage?: string;
            whyThisMatters?: string;
            indicator?: string;
            options?: Record<string, string>; // option.value -> localized label
        }
    >;
    outcomes?: Record<string, { title?: string; summary?: string; recommendations?: string[] }>;
}

export type IFlowTranslations = Partial<Record<FlowLanguage, IFlowTranslationBundle>>;

export interface IFlowDefinition {
    _id: Schema.Types.ObjectId;
    slug: string; // e.g. "breastfeeding-pain-v1"
    name: string;
    version: number;
    status: FlowDefinitionStatus;
    reminderIntervalMins: number;
    notificationTemplates: INotificationTemplates[];
    startNodeId: string;
    nodes: IFlowNode[];
    outcomes: Array<{
        key: string; // e.g. "mild_pain"
        title: string;
        summary: string;
        recommendations: string[];
        nextAction: string | null;
    }>;
    translations?: IFlowTranslations;
    createdBy: Schema.Types.ObjectId;
    createdAt: Date;
    updatedAt: Date;
}

export enum FlowInstanceStateEnum {
    ACTIVE = "ACTIVE",
    COMPLETED = "COMPLETED",
    REMIND_ME_LATER = "REMIND_ME_LATER",
    ABORTED = "ABORTED",
    EXPIRED = "EXPIRED",
    PENDING = "PENDING",
}
export type FlowInstanceState =
    | FlowInstanceStateEnum.ACTIVE
    | FlowInstanceStateEnum.COMPLETED
    | FlowInstanceStateEnum.REMIND_ME_LATER
    | FlowInstanceStateEnum.ABORTED
    | FlowInstanceStateEnum.EXPIRED
    | FlowInstanceStateEnum.PENDING;

export interface IFlowInstance {
    _id: Schema.Types.ObjectId;
    userId: Schema.Types.ObjectId;
    conversationId: Schema.Types.ObjectId;
    flowDefId: Schema.Types.ObjectId;
    flowSlug: string;
    version: number;
    postpartumWeek: number;
    postpartumDays: number;
    /** Subject of a per-child flow (baby-onboarding-v1); null for every mother flow. */
    subjectChildId: Schema.Types.ObjectId | null;
    state: FlowInstanceState;
    cursorNodeId: string | null;
    variables: Record<string, any>;
    outcome: {
        key: string;
        title: string;
        summary: string;
        recommendations: string[];
    } | null;
    createdAt: Date;
    updatedAt: Date;
}

export enum AnswerTypeEnum {
    SINGLE = "SINGLE",
    MULTI = "MULTI",
    FREE = "FREE",
}
export type AnswerType = AnswerTypeEnum.SINGLE | AnswerTypeEnum.MULTI | AnswerTypeEnum.FREE;

export interface IFlowResponse {
    _id: Schema.Types.ObjectId;
    flowInstanceId: Schema.Types.ObjectId;
    flowDefId: Schema.Types.ObjectId;
    nodeId: string;
    answer: {
        type: AnswerType;
        selectedKeys: number[] | null;
        freeText: string | null;
    };
    computed: Record<string, any> | null;
    createdAt: Date;
    updatedAt: Date;
    idempotencyKey: string;
}

export interface QuestionPayload {
    askId: number;
    uuid?: string | undefined;
    type: QuestionSourceEnum;
    id: string;
    flowInstanceId: string;
    text: string;
    educationalMessage: string;
    whyThisMatters: string;
    options: Array<{
        id: string;
        label: string;
        value: any;
    }>;
    nodeType?: FlowNodeType;
}

export interface EndFlowPayload {
    type: "end_flow";
    message: string;
    flowType: string;
}

export interface AuthenticatedRequest extends Request {
    user: IUser & { _id: string };
}

export enum FlowTypeEnum {
    ONBOARDING = "ONBOARDING",
    CHECK_IN = "CHECK_IN",
    CHATBOT = "CHATBOT",
}

export type FlowType = FlowTypeEnum.ONBOARDING | FlowTypeEnum.CHECK_IN | FlowTypeEnum.CHATBOT;

export type AIGreetingMessage = AILLMResponse;

export type AILLMResponse = {
    sessionId?: string;
    conversationId?: ObjectId;
    id: string;
    type: "ai_message";
    text?: string;
    timestamp: number;
    response: Record<string, unknown>;
    nodeType?: FlowNodeType;
    /** Drives the "Connect" button in the chat bubble. Empty means no button. */
    suggestedExperts?: ISuggestedExpert[];
    /** Article/video cards under the answer (max 2, max 1 locked). Empty means none. */
    suggestedContents?: ISuggestedContent[];
    /**
     * Drives the "Request a call with a VivaMama counsellor" button, which opens the
     * same booking sheet as the chat's Experts chip. Set by the chatbot when the answer
     * offers the counsellor (mental health, client review row 9).
     */
    suggestCounsellor?: boolean;
    /** BUG-024: show "Add your health details" under this answer. */
    suggestHistory?: boolean;
    /** Drives the "Save this log?" card in the chat bubble. Empty means no card. */
    pendingLogs?: IPendingLog[];
    /**
     * Set when she answered an earlier card by typing "yes"/"no": that message's card
     * items as they now stand, so the app can update it in place.
     */
    updatedPendingLogs?: { messageId: string; pendingLogs: IPendingLog[] };
    /** The clientMessageId of the turn this answers. */
    replyTo?: string | null;
    /** Set on the reply to an attachment turn. */
    attachment?: { verdict: string; reasonCode?: string | null } | null;
    /** Her AI allowance after this turn, when a refund changed it. */
    quota?: { used: number; limit: number | null; remaining: number | null } | null;
};

/** Sent instead of an answer when her turn could not be processed. */
export type AIErrorEvent = {
    type: "ai_error";
    replyTo: string | null;
    code: "AI_UNAVAILABLE" | "ATTACHMENT_PROCESSING_FAILED";
    timestamp: number;
    quota?: { used: number; limit: number | null; remaining: number | null } | null;
};

export type AnswerData = {
    type: AnswerTypeEnum;
    freeText: string | null;
    /** Scores of the selected options — drives scoring, elimination, sentinels. */
    selectedKeys: number[] | null;
    /**
     * `value` tokens of the selected options. Unique per node, so unlike
     * `selectedKeys` this identifies exactly what the user chose even when
     * several options share a score.
     */
    selectedValues?: string[] | null;
};

export enum QuestionSourceEnum {
    AI_Message = "ai_message",
    GUIDED_FLOW = "GUIDED_FLOW",
}

// ============================================
// Enums
// ============================================

/**
 * Alias of FlowInstanceStateEnum, kept for the check-in call sites that read better
 * with this name.
 *
 * It used to be a separate enum declaring a subset of the same string values, and the two
 * were mixed inside single expressions (`$in: [WeeklyCheckinState.PENDING,
 * FlowInstanceStateEnum.ACTIVE]`). Harmless at runtime, but it meant no single list of
 * legal states existed. There is now exactly one.
 *
 * Meaning of each, for a check-in: PENDING = opened by the week job, never touched;
 * ACTIVE = started, partly answered; COMPLETED = finished; EXPIRED = its week ended first.
 */
export const WeeklyCheckinState = FlowInstanceStateEnum;
export type WeeklyCheckinState = FlowInstanceStateEnum;

export enum WeeklyCheckinErrorType {
    FLOW_NOT_FOUND = "FLOW_NOT_FOUND",
    INSTANCE_NOT_FOUND = "INSTANCE_NOT_FOUND",
    ALREADY_COMPLETED = "ALREADY_COMPLETED",
    WEEK_MISMATCH = "WEEK_MISMATCH",
    USER_NOT_FOUND = "USER_NOT_FOUND",
    INVALID_NODE = "INVALID_NODE",
    CONNECTION_ERROR = "CONNECTION_ERROR",
}

// ============================================
// Request/Response Types
// ============================================

export interface WeeklyCheckinSSEParams {
    userId: string;
    week: number;
    flowSlug: string;
}

export interface WeeklyCheckinAnswerParams {
    userId: string;
    flowInstanceId: string;
    nodeId: string;
    week: number;
    selectedKeys?: number[];
    freeText?: string;
    idempotencyKey?: string; // For idempotent answer submission
}

export interface WeeklyCheckinResponse {
    success: boolean;
    message: string;
    data?: {
        flowInstanceId?: string;
        week?: number;
        state?: WeeklyCheckinState;
        nextNodeId?: string;
    };
}

// ============================================
// Service Types
// ============================================

export interface IWeeklyCheckinContext {
    user: IUser;
    flowDefinition: IFlowDefinition;
    flowInstance: IFlowInstance;
    week: number;
    res: Response;
}

export interface IWeeklyCheckinQuestion {
    type: string;
    uuid?: string;
    id: string;
    flowInstanceId: string;
    week: number;
    text: string;
    educationalMessage?: string;
    whyThisMatters?: string;
    options: IWeeklyCheckinOption[];
    nodeType: string;
    askId: number;
}

export interface IWeeklyCheckinOption {
    id: string;
    label: string;
    value: string;
    score: number;
}

export interface IWeeklyCheckinEndPayload {
    type: "end_flow";
    text: string;
    flowType: FlowType;
    week: number;
}

// ============================================
// Cron Job Types
// ============================================

export interface WeeklyCheckinTriggerResult {
    userId: string;
    week: number;
    triggered: boolean;
    reason?: string;
    flowInstanceId?: string;
}

export interface WeeklyCheckinCronJobResult {
    processedUsers: number;
    triggeredCount: number;
    skippedCount: number;
    errorCount: number;
    results: WeeklyCheckinTriggerResult[];
}

// ============================================
// Validation Types
// ============================================

export interface WeeklyCheckinValidation {
    isValid: boolean;
    error?: {
        type: WeeklyCheckinErrorType;
        message: string;
    };
    flowInstance?: IFlowInstance;
}

// ============================================
// Node Eligibility Types
// ============================================

export interface NodeEligibilityResult {
    isEligible: boolean;
    reason?: string | undefined;
}

export interface NodeEligibilityContext {
    node: IFlowNode;
    week: number;
    isBreastfeeding: boolean;
    userId: string;
    flowInstance: IFlowInstance;
}
