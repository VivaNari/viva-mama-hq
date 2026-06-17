import { Schema } from "mongoose";
import { FlowLanguage } from "./chat.types";

/**
 * Translatable display fields of a product for one non-default language.
 * Any field may be omitted; the base (English) value is the fallback.
 */
export interface IProductTranslationBundle {
    productName?: string;
    productDescription?: string;
    productCategory?: string;
    productPriceRange?: string;
    safetyFlag?: string;
}

export type IProductTranslations = Partial<Record<FlowLanguage, IProductTranslationBundle>>;

export interface IProduct {
    _id: Schema.Types.ObjectId;
    productImageURL: string;
    productName: string;
    productAffiliateLink: string;
    userCategory: string;
    validWeekStart: number;
    validWeekEnd: number;
    productCategory: string;
    productDescription: string;
    productPriceRange: string;
    safetyFlag: string;
    translations?: IProductTranslations;
}
