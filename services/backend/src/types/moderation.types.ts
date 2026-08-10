import { Document, Schema } from "mongoose";

/**
 * What is being reported.
 *
 * `AI_MESSAGE` is declared here but not yet produced by any client: Play's
 * AI-Generated Content policy requires an in-app way to flag offensive model output
 * (blocker B5), and that is the same queue with a different target. Declaring it now
 * keeps B5 from growing a second, parallel reporting system.
 */
export enum EReportTargetType {
    VIVA_CLUB_POST = "VIVA_CLUB_POST",
    VIVA_CLUB_COMMENT = "VIVA_CLUB_COMMENT",
    AI_MESSAGE = "AI_MESSAGE",
}

/**
 * SELF_HARM is deliberately separate from HARASSMENT. In a postpartum mental-health
 * community it is a welfare signal rather than a content complaint, and the admin
 * queue sorts it to the top for that reason.
 */
export enum EReportReason {
    SPAM = "SPAM",
    HARASSMENT = "HARASSMENT",
    HATE = "HATE",
    SELF_HARM = "SELF_HARM",
    MISINFORMATION = "MISINFORMATION",
    SEXUAL = "SEXUAL",
    OTHER = "OTHER",
}

export enum EReportStatus {
    PENDING = "PENDING",
    ACTIONED = "ACTIONED",
    DISMISSED = "DISMISSED",
}

/** What a reviewer did with a report. */
export enum EReportAction {
    REMOVE = "REMOVE",
    DISMISS = "DISMISS",
    BAN_AUTHOR = "BAN_AUTHOR",
}

/**
 * Visibility of a piece of user-generated content.
 *
 * Read filters must be written as "not hidden and not removed" rather than
 * "equals VISIBLE": rows that predate this field have no `moderation` key at all, and
 * a positive match would make every existing post disappear from the feed.
 */
export enum EModerationStatus {
    VISIBLE = "VISIBLE",
    AUTO_HIDDEN = "AUTO_HIDDEN",
    REMOVED = "REMOVED",
}

/** Distinct reporters needed before content hides itself pending review. */
export const AUTO_HIDE_REPORT_THRESHOLD = 3;

export interface IModerationState {
    status: EModerationStatus;
    reportCount: number;
    hiddenAt: Date | null;
}

export interface IReport extends Document {
    targetType: EReportTargetType;
    targetId: Schema.Types.ObjectId;
    /** Author of the reported content. Null for targets that have no user author. */
    targetAuthor: Schema.Types.ObjectId | null;
    reporter: Schema.Types.ObjectId;
    reason: EReportReason;
    details: string | null;
    /**
     * The reported text as it read when reported. The author can delete their post
     * before anyone reviews it; without this the queue shows an empty row and the
     * report cannot be judged.
     */
    snapshot: string;
    status: EReportStatus;
    reviewedBy: Schema.Types.ObjectId | null;
    reviewedAt: Date | null;
    reviewerNote: string | null;
    createdAt: Date;
    updatedAt: Date;
}
