import { Document } from "mongoose";
import { FlowLanguage } from "./chat.types";

export enum EExpertCategory {
    GYNECOLOGIST = "GYNECOLOGIST",
    PEDIATRICIAN = "PEDIATRICIAN",
    NUTRITIONIST = "NUTRITIONIST",
    LACTATION_CONSULTANT = "LACTATION_CONSULTANT",
}

/**
 * Translatable display fields of an expert for one non-default language.
 * Any field may be omitted; the base (English) value is the fallback.
 */
export interface IExpertTranslationBundle {
    name?: string;
    speciality?: string;
    qualification?: string;
    bio?: string;
}

export type IExpertTranslations = Partial<Record<FlowLanguage, IExpertTranslationBundle>>;

export interface IExpert extends Document {
    name: string;
    speciality: string;
    category: EExpertCategory;
    referralCode?: string;
    qualification: string;
    yearsOfExperience: number;
    bio: string;
    photograph: string;
    remuneration: number;
    isActive: boolean;
    translations?: IExpertTranslations;
}
