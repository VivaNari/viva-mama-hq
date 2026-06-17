import { Schema } from "mongoose";
import { EUserCategory } from "./user.types";
import { FlowLanguage } from "./chat.types";

/**
 * Translatable display fields of a content article for one non-default
 * language. `contentBody`, when present, is a full parallel array that
 * replaces the base body (same order; VIDEO/IMAGE bodies usually carry the
 * same URL). Any field may be omitted; the base (English) value is used.
 */
export interface IContentTranslationBundle {
    featuredTitle?: string;
    contentBody?: IContentBody[];
}

export type IContentTranslations = Partial<Record<FlowLanguage, IContentTranslationBundle>>;

export interface IContent {
    _id: Schema.Types.ObjectId;
    featuredImage: string;
    featuredTitle: string;
    category: EUserCategory;
    validWeekStart: number;
    validWeekEnd: number;
    authors: Schema.Types.ObjectId[];
    reviewers: Schema.Types.ObjectId[];
    contentBody: IContentBody[];
    translations?: IContentTranslations;
}

export enum ContentBodyTypeEnum {
    IMAGE = "IMAGE",
    HEADING = "HEADING",
    SUBHEADING = "SUBHEADING",
    PARAGRAPH = "PARAGRAPH",
    VIDEO = "VIDEO",
}

export interface IContentBody {
    contentType: ContentBodyTypeEnum;
    body: string;
}
