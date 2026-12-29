import { Schema } from "mongoose";
import { IVoicePreferences } from "../constants/voice";
import { FlowLanguage } from "./chat.types";
import { IUserSubscriptionSnapshot } from "./subscription.types";
import { ICapabilityOverride } from "../services/entitlements/entitlement.config";

declare global {
    // eslint-disable-next-line @typescript-eslint/no-namespace
    namespace Express {
        interface Request {
            user: IJWTDecodedUser;
        }
    }
}
export interface IChildBirthMeasurements {
    head_circumference_cm?: number;
    length_cm?: number;
    weight_grams?: number;
}

/**
 * A vaccination visit the daily age-reminder job is still nudging about for this child.
 *
 * Added the day the visit's due window opens; removed once every dose in it is logged,
 * which is what stops the recurrence — the same "clear it once satisfied" shape
 * `reminders_sent` uses on `consultation.schema.ts`.
 */
export interface IPendingVaccinationReminder {
    visitKey: string;
    firstDueOn: Date;
    lastRemindedOn?: Date | null;
}

/** Same shape as `IPendingVaccinationReminder`, for a milestone band instead of a visit. */
export interface IPendingMilestoneReminder {
    bandKey: string;
    firstDueOn: Date;
    lastRemindedOn?: Date | null;
}

export interface IChild {
    _id?: Schema.Types.ObjectId;
    // Optional at the type/schema level so the baby-onboarding flow can push a DRAFT child
    // before the first question is answered. Still required by child.validator.ts on the
    // direct POST /api/v1/child path.
    name?: string;
    date_of_birth?: Date;
    sex?: "Male" | "Female" | "Other";
    vaccination_sector?: EVaccinationSector;
    /**
     * How this child is fed right now, as set from the feeding log.
     *
     * Per child rather than per mother, which is where the same question already lives
     * (`onboarding_data.feeding_method`, asked of postpartum mothers). A mother with a
     * toddler and a newborn feeds them differently, and the onboarding answer cannot say
     * so. It shares `FeedingMethodEnum` with her answer deliberately: the child's default
     * is seeded from hers, and one vocabulary makes that an assignment rather than a
     * mapping table.
     *
     * Absent until she changes it or logs a feed — an absent value falls back to hers.
     */
    feeding_method?: FeedingMethodEnum;
    /**
     * When complementary feeding started. Absent means it has not.
     *
     * A date rather than a flag because the date is the clinically interesting part — the
     * MCP card treats "started solids at six months" as its own milestone — and because a
     * flag could not answer "when".
     */
    solids_started_on?: Date | null;
    birth_measurements?: IChildBirthMeasurements;
    onboarding_status?: EChildOnboardingStatus;
    onboarded_at?: Date;
    child_id?: number;
    /** Vaccination visits the daily age-reminder job is currently nudging this child about. */
    pending_vaccination_reminders?: IPendingVaccinationReminder[];
    /** Milestone bands the daily age-reminder job is currently nudging this child about. */
    pending_milestone_reminders?: IPendingMilestoneReminder[];
}

export enum ESex {
    MALE = "Male",
    FEMALE = "Female",
    // Retained for the existing POST /api/v1/child contract and any row already carrying
    // it. The baby-onboarding flow deliberately offers only MALE and FEMALE.
    OTHER = "Other",
}

export enum EVaccinationSector {
    PUBLIC = "public",
    PRIVATE = "private",
}

export enum EChildOnboardingStatus {
    // Pushed when the baby-onboarding flow starts, before any answer has landed. Filtered
    // out of the dashboard's child strip so a half-finished add never shows up as a child.
    DRAFT = "DRAFT",
    COMPLETED = "COMPLETED",
}

export enum EUserRole {
    USER = "USER",
    SUPER_ADMIN = "SUPER_ADMIN",
}

export interface IJWTDecodedUser {
    _id: string;
    email: string | null;
    mobile_number: string | null;
    is_onboarded: {
        is_questionnaire_completed: boolean;
        is_subscription_completed: boolean;
    };
    user_id: number;
    // Absent on tokens minted before roles existed. Treat missing as USER.
    role?: EUserRole;
}

export interface IUser {
    _id: Schema.Types.ObjectId;
    user_id: number;
    user_category: EUserCategory;
    role: EUserRole;
    // bcrypt hash, staff accounts only (they sign in with `email` + this). Optional
    // because the schema marks it `select: false` — it is absent from every read that
    // doesn't ask for it by name, and only the admin login path ever does.
    password?: string | null;
    email: string;
    mobile_number: string | null;
    country_code: string | null;
    profile_picture: string | null;
    is_onboarded: {
        is_questionnaire_completed: boolean;
        is_subscription_completed: boolean;
    };
    /** BUG-023: health history reminders sent so far. */
    history_reminders?: {
        started_at: Date | null;
        count: number;
        last_sent_at: Date | null;
    };
    /** BUG-029: when the last Journey nudge was sent. */
    journey_nudged_at?: Date | null;
    childs: IChild[] | [];
    partner_referral_code: string | null;
    referral_code: string | null;
    referred_user_id: number | null;
    referred_user_object_id: Schema.Types.ObjectId | null;
    expert_referral_code: string | null;
    referred_by_expert_id: Schema.Types.ObjectId | null;
    referred_by_organization_id: Schema.Types.ObjectId | null;
    referral_program_id: Schema.Types.ObjectId | null;
    /** Per-user narrowings of the tier matrix. Never widens — see `resolveRule`. */
    entitlement_overrides: ICapabilityOverride[];
    /** Consent to Viva reading attached health documents. Null until she agrees. */
    chat_attachment_consent: { version: string; acceptedAt: Date } | null;
    /** Consent to keeping her health records until she deletes them. Null until she agrees. */
    health_records_consent: { version: string; acceptedAt: Date } | null;
    FCM_token: string;
    preferred_language: FlowLanguage;
    /** Read-aloud voice choices; null until she changes them (BUG-005). */
    voice_preferences?: Partial<IVoicePreferences> | null;
    current_weekdays: {
        weeks: number | null;
        days: number | null;
        upcoming_checkin_due_days: number;
        previous_checkin_due_days: number;
    };
    previous_weekly_checkin_due_days: number;
    upcoming_weekly_checkin_due_days: number;
    is_breastfeeding_currently: boolean;
    onboarding_data: {
        preferred_name: string | null;
        date_of_birth: Date | null;
        location: string | null;
        is_not_pragnant_yet: boolean | null;
        delivery_date: Date | null;
        /** Moved to postpartum by the due-date job; she has not confirmed the birth date. */
        delivery_date_estimated?: boolean;
        /** When she tapped "My labour has started". */
        labour_started_at?: Date | null;
        conception_method: ConceptionMethod | null;
        pregnancy_conditions: PregnancyConditionEnum[] | [];
        delivery_type: DeliveryTypeEnum | null;
        delivery_outcome: DeliveryOutcomeEnum | null;
        /**
         * How she is feeding her baby. Asked only of postpartum mothers, so it stays
         * null for NP and NN — and for everyone who onboarded before the question
         * existed. It is what `is_breastfeeding_currently` is derived from.
         */
        feeding_method: FeedingMethodEnum | null;
        past_medications: PastMedicationEnum[] | [];
        current_medications: CurrentMedicationEnum[] | [];
        tobacco_use: TobaccoUseEnum | null;
        alcohol_use: AlcoholUseEnum | null;
        social_support: SocialSupportEnum | null;
        parity: ParityEnum | null;
        /**
         * Where she takes care: public (government) or private. Sets the route for her
         * logs, schedules and reminders. Null until onboarding asks it.
         */
        care_model?: ECareModel | null;
        /** Height in cm, for BMI. Null until onboarding or Edit Profile records it. */
        height_cm?: number | null;
        /** Her answer to "Do you have an ABHA ID number?". Null means never asked. */
        abha_status?: EAbhaStatus | null;
        /** How she chose to give it. Decides which follow-up question she sees. */
        abha_capture_method?: EAbhaCaptureMethod | null;
        /** Encrypted, and `select: false`. Never send this to a client. */
        abha_number?: string | null;
        /** Last four digits, for showing the number masked. */
        abha_number_last4?: string | null;
        /** The health record holding the card photo, when she uploaded one. */
        abha_record_id?: Schema.Types.ObjectId | null;
        /** Name of the hospital she takes care from. Optional. */
        care_facility?: string | null;
        /** Conditions she has been told about at any time, for high-risk tagging. */
        health_history?: HealthHistoryEnum[];
        /** Counting the current pregnancy. Only asked when this is not her first. */
        pregnancies_count?: number | null;
        living_children_count?: number | null;
        /** Derived, and `select: false`. Not shown in the app or passed to the chatbot. */
        risk_flags?: IRiskFlags | null;
        onboarded_at: Date | null;
    };
    subscription: IUserSubscriptionSnapshot;
    /** Viva Club: users this account has blocked. */
    blockedUsers: Schema.Types.ObjectId[];
    /** Viva Club: barred from posting and commenting by a reviewer. */
    communityBanned: boolean;
    consents: {
        type: "privacy_policy" | "terms_of_use" | "community_guidelines";
        version: string;
        acceptedAt: Date;
    }[];
    /** Mood checks from the chat (Clinician Rule A5). Scores only. */
    mood_screenings: IMoodScreening[];
}

export interface IMoodScreening {
    tool: "PHQ-2" | "EPDS";
    score: number;
    outcome: "support" | "watch" | "refer" | "refer_anxiety" | "self_harm";
    stage: "pregnancy" | "postpartum" | null;
    anxiety_score: number | null;
    self_harm: boolean | null;
    phq2_score: number | null;
    language: string;
    version: string;
    completed_at: Date;
}

export interface IGoogleLoginPayload {
    name: string;
    email: string;
    picture: string;
    FCM_token?: string | null;
}

export type TTokenSource = "header" | "query";

export enum ECareModel {
    PUBLIC = "public",
    PRIVATE = "private",
}

export enum EUserCategory {
    PP = "PP", // Postpartum_Women
    NP = "NP", // Non_Postpartum_Pregnant Women
    NN = "NN", // Non-Postpartum Non-Pregnant Women
}

export type TUsercategory = EUserCategory.NN | EUserCategory.PP | EUserCategory.NP;

export enum ConceptionMethod {
    NATURAL = "natural",
    IVF = "ivf",
}

export enum PregnancyConditionEnum {
    ANEMIA = "anemia",
    GESTATIONAL_DIABETES = "gestational_diabetes",
    HIGH_BP = "high_bp",
    OBESITY = "obesity",
    THYROID = "thyroid",
    FIBROIDS = "fibroids",
    TWIN = "twin",
    NONE = "none",
}

export enum DeliveryTypeEnum {
    VAGINAL = "vaginal",
    C_SECTION = "c_section",
}

export enum DeliveryOutcomeEnum {
    LIVE_BIRTH = "live_birth",
    STILL_BIRTH = "still_birth",
}

/**
 * How the mother is feeding her baby, captured in onboarding.
 *
 * MIXED counts as breastfeeding: `is_breastfeeding_currently` is derived as
 * "anything but NOT_BREASTFEEDING", because the lactation check-in questions and the
 * score engine are relevant to a mother who is partly breastfeeding.
 */
export enum FeedingMethodEnum {
    ONLY_BREASTMILK = "only_breastmilk",
    MIXED = "mixed",
    NOT_BREASTFEEDING = "not_breastfeeding",
}

export enum PastMedicationEnum {
    PMOS = "pmos",
    ANEMIA = "history_anemia",
    THYROID = "history_thyroid",
    DIABETES = "history_diabetes",
    DEPRESSION = "history_depression",
    ANXIETY = "history_anxiety",
    NONE = "history_none",
}

export enum CurrentMedicationEnum {
    THYROID = "meds_thyroid",
    DIABETES = "meds_diabetes",
    BP = "meds_bp",
    DEPRESSION = "meds_depression",
    ANXIETY = "meds_anxiety",
    NONE = "meds_none",
}

export enum TobaccoUseEnum {
    NEVER = "never",
    OCCASIONALLY = "occasionally",
    REGULARLY = "regularly",
}

export enum AlcoholUseEnum {
    NEVER = "never",
    OCCASIONALLY = "occasionally",
    REGULARLY = "regularly",
}

export enum SocialSupportEnum {
    FAMILY_HELP = "family_help",
    PARTNER_SHARED = "partner_shared",
    MANAGE_ALONE = "manage_alone",
}

export enum ParityEnum {
    FIRST_TIME = "first_time",
    MULTIPAROUS = "multiparous",
}

export enum EAbhaStatus {
    YES = "yes",
    NO = "no",
    SKIPPED = "skip",
}

export enum EAbhaCaptureMethod {
    TYPE = "type",
    UPLOAD = "upload",
}

export enum HealthHistoryEnum {
    PRIOR_GDM = "prior_gdm",
    HIGH_BP = "chronic_or_past_high_bp",
    PRE_ECLAMPSIA = "pre_eclampsia",
    ANAEMIA = "anaemia_or_low_hb",
    NONE = "history_conditions_none",
}

export interface IRiskFlags {
    prior_gdm: boolean;
    pregnancy_hypertension: boolean;
    anaemia_history: boolean;
    previous_loss: boolean;
    age_risk: boolean;
    high_parity: boolean;
}
