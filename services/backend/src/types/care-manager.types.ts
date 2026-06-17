import { Document } from "mongoose";
import { FlowLanguage } from "./chat.types";

/** Translatable display fields of a care manager for one non-default language. */
export interface ICareManagerTranslationBundle {
    name?: string;
}

export type ICareManagerTranslations = Partial<
    Record<FlowLanguage, ICareManagerTranslationBundle>
>;

export interface ICareManager extends Document {
    name: string;
    email: string;
    phoneNumber: string;
    imageUrl?: string;
    translations?: ICareManagerTranslations;
}
