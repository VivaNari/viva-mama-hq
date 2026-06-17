import { Schema, Types } from "mongoose";
import { FlowLanguage } from "./chat.types";

/** Localized recommendation text for one category, within a history snapshot. */
export interface IRecommendationHistoryRecText {
    title?: string;
    goingWell?: string;
    needsHelp?: string;
    celebrate?: string[];
    tips?: string[];
    next?: string[];
}

/**
 * Full localized text of a history snapshot for one language: the overall
 * tagline plus the per-category recommendation text. Logic fields (scores,
 * zones) are language-neutral and stay on the base document.
 */
export interface IRecommendationHistoryTranslationBundle {
    tagline?: string;
    individualRecommendations: {
        physical: IRecommendationHistoryRecText;
        lactation: IRecommendationHistoryRecText;
        emotional: IRecommendationHistoryRecText;
    };
}

export type IRecommendationHistoryTranslations = Partial<
    Record<FlowLanguage, IRecommendationHistoryTranslationBundle>
>;

export interface IRecommendationHistory {
    userId: Schema.Types.ObjectId | string;
    week: number;
    finalScore: number;
    zone: "RED" | "YELLOW" | "GREEN";
    breastfeeding: boolean;
    tagline: string;
    individualRecommendations: {
        physical: {
            recommendation: {
                title: string;
                goingWell: string;
                needsHelp?: string;
                celebrate?: string[];
                tips?: string[];
                next?: string[];
            };
            score: number;
            zone: "RED" | "YELLOW" | "GREEN";
        };
        lactation: {
            recommendation: {
                title: string;
                goingWell: string;
                needsHelp?: string;
                celebrate?: string[];
                tips?: string[];
                next?: string[];
            };
            score: number;
            zone: "RED" | "YELLOW" | "GREEN";
        };
        emotional: {
            recommendation: {
                title: string;
                goingWell: string;
                needsHelp?: string;
                celebrate?: string[];
                tips?: string[];
                next?: string[];
            };
            score: number;
            zone: "RED" | "YELLOW" | "GREEN";
        };
    };
    categoryScores: {
        physical: { raw: number; weighted: number };
        lactation: { raw: number; weighted: number };
        emotional: { raw: number; weighted: number };
    };
    checkinAnswersDump: {
        question: string;
        answer: string | number | boolean;
    }[];
    /**
     * Per-language copies of the snapshot's display text, frozen at check-in
     * time. The read endpoints swap the base `tagline`/`individualRecommendations`
     * text for the requested language; logic fields are never duplicated here.
     */
    translations?: IRecommendationHistoryTranslations;
}
