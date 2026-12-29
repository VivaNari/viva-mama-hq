import mongoose, { Schema } from "mongoose";
import { VOICE_PACES, VOICE_SPEAKERS } from "../../constants/voice";
import {
    CARE_FACILITY_MAX_LENGTH,
    LIVING_CHILDREN_BOUNDS,
    PREGNANCIES_BOUNDS,
} from "../../constants/onboarding";
import {
    EAbhaCaptureMethod,
    EAbhaStatus,
    ECareModel,
    EChildOnboardingStatus,
    ESex,
    EUserCategory,
    EUserRole,
    EVaccinationSector,
    FeedingMethodEnum,
    IChild,
    IUser,
    TUsercategory,
} from "../../types";
import { FlowLanguageEnum } from "../../types/chat.types";
import {
    EBillingMode,
    EPlanCode,
    ESubscriptionStatus,
    ESubscriptionTier,
} from "../../types/subscription.types";
const AutoIncrement = require("mongoose-sequence")(mongoose);

const childSchema = new Schema<IChild>(
    {
        child_id: {
            type: Number,
        },
        // name and date_of_birth are deliberately NOT required.
        //
        // The baby-onboarding flow pushes a DRAFT child at flow start, before the first
        // question has been answered, so it has something stable to project answers into
        // and to resume against. `required: true` here made that push fail under
        // runValidators. The direct POST /api/v1/child path still enforces both through
        // child.validator.ts, so that contract is unchanged.
        name: {
            type: String,
        },
        date_of_birth: {
            type: Date,
        },
        sex: {
            type: String,
            enum: [ESex.MALE, ESex.FEMALE, ESex.OTHER],
        },
        vaccination_sector: {
            type: String,
            enum: Object.values(EVaccinationSector),
        },
        // Set from the feeding log, not from onboarding — the baby flow has no feeding
        // question. Shares the mother's vocabulary so her answer can seed this one.
        feeding_method: {
            type: String,
            enum: Object.values(FeedingMethodEnum),
        },
        // Absent until complementary feeding starts, and settable back to null if it turns
        // out it had not. Guarded at six months in the controller, not here: a schema
        // cannot see the date of birth sitting next to it.
        solids_started_on: {
            type: Date,
            default: null,
        },
        birth_measurements: {
            head_circumference_cm: { type: Number },
            length_cm: { type: Number },
            weight_grams: { type: Number },
        },
        onboarding_status: {
            type: String,
            enum: Object.values(EChildOnboardingStatus),
            default: EChildOnboardingStatus.DRAFT,
        },
        onboarded_at: {
            type: Date,
        },
        // Tracking rows for the daily age-reminder job, not user-facing data — `_id: false`
        // because nothing ever addresses one on its own. `default: []` covers every child
        // created from here on; children that predate this field are backfilled by
        // backfill-baby-reminder-fields.step.ts, since Mongoose does not retroactively
        // apply a schema default to a document that is only read, never re-saved.
        pending_vaccination_reminders: {
            type: [
                {
                    _id: false,
                    visitKey: { type: String, required: true },
                    firstDueOn: { type: Date, required: true },
                    lastRemindedOn: { type: Date, default: null },
                },
            ],
            default: [],
        },
        pending_milestone_reminders: {
            type: [
                {
                    _id: false,
                    bandKey: { type: String, required: true },
                    firstDueOn: { type: Date, required: true },
                    lastRemindedOn: { type: Date, default: null },
                },
            ],
            default: [],
        },
    },
    {
        timestamps: true,
    },
);

const userSchema = new Schema<IUser>(
    {
        user_id: {
            type: Number,
        },
        user_category: {
            type: String,
            default: null,
            enum: Object.values(EUserCategory),
        },
        role: {
            type: String,
            enum: Object.values(EUserRole),
            default: EUserRole.USER,
            index: true,
        },
        // bcrypt hash, staff accounts only — administrators sign in with their email.
        // `select: false` keeps it out of every read that doesn't ask for it by name,
        // including BaseService.find and the admin listing endpoint.
        password: {
            type: String,
            default: null,
            select: false,
        },
        email: {
            type: String,
            lowercase: true,
            trim: true,
            default: null,
        },
        mobile_number: {
            type: String,
            default: null,
        },
        country_code: {
            type: String,
            default: null,
        },
        profile_picture: {
            type: String,
            default: null,
        },
        is_onboarded: {
            is_questionnaire_completed: {
                type: Boolean,
                default: false,
            },
            is_subscription_completed: {
                type: Boolean,
                default: false,
            },
        },
        // BUG-023: reminders to fill her health history. `started_at` is when the job
        // first saw her with something missing; reminders go on day 1, 3, 7, 21 and 35.
        history_reminders: {
            started_at: { type: Date, default: null },
            count: { type: Number, default: 0 },
            last_sent_at: { type: Date, default: null },
        },
        // BUG-029: the last Journey nudge (birth confirmation or a check), one a day at most.
        journey_nudged_at: { type: Date, default: null },
        childs: {
            type: [childSchema],
            default: [],
        },
        partner_referral_code: {
            type: String,
            default: null,
        },
        referral_code: {
            type: String,
            unique: true,
            sparse: true,
        },
        referred_user_id: {
            type: Number,
            default: null,
        },
        referred_user_object_id: {
            type: Schema.Types.ObjectId,
            ref: "users",
            default: null,
        },
        expert_referral_code: {
            type: String,
            default: null,
        },
        referred_by_expert_id: {
            type: Schema.Types.ObjectId,
            ref: "experts",
            default: null,
        },
        referred_by_organization_id: {
            type: Schema.Types.ObjectId,
            ref: "organizations",
            default: null,
        },
        referral_program_id: {
            type: Schema.Types.ObjectId,
            ref: "referral_programs",
            default: null,
        },
        // Per-user narrowings of the tier matrix, copied here from the referral program
        // at redemption. Denormalized so the entitlement hot path stays one user read —
        // resolveFor already loads this document, and joining a program on every
        // capability check would put a second query in front of every gated request.
        //
        // Narrowing only: see resolveRule in entitlement.config.ts for why an override
        // can never widen access.
        entitlement_overrides: {
            type: [
                {
                    _id: false,
                    capability: { type: String, required: true },
                    access: { type: String, required: true },
                },
            ],
            default: [],
        },
        // Her explicit consent to Viva reading the health documents she attaches in
        // chat (DPDP: sensitive personal data). Versioned, so a change to what she
        // agreed to asks her again.
        chat_attachment_consent: {
            type: new Schema({ version: String, acceptedAt: Date }, { _id: false }),
            default: null,
        },
        // Consent to keeping her health records (files and their summaries) until she
        // deletes them. Separate from chat: those files are deleted after 90 days.
        health_records_consent: {
            type: new Schema({ version: String, acceptedAt: Date }, { _id: false }),
            default: null,
        },
        FCM_token: {
            type: String,
        },
        preferred_language: {
            type: String,
            enum: Object.values(FlowLanguageEnum),
            default: FlowLanguageEnum.EN,
        },
        // Read-aloud voice (BUG-005). Null until she changes it: the defaults apply.
        voice_preferences: {
            type: new Schema(
                {
                    speaker: { type: String, enum: VOICE_SPEAKERS },
                    pace: { type: String, enum: VOICE_PACES },
                },
                { _id: false },
            ),
            default: null,
        },
        current_weekdays: {
            weeks: {
                type: Number,
                default: 1,
            },
            days: {
                type: Number,
                default: null,
            },
            upcoming_checkin_due_days: {
                type: Number,
                default: 0,
            },
            previous_checkin_due_days: {
                type: Number,
                default: 0,
            },
        },
        is_breastfeeding_currently: Boolean,
        onboarding_data: {
            preferred_name: {
                type: String,
                default: null,
            },
            date_of_birth: {
                type: Date,
                default: null,
            },
            location: {
                type: String,
                default: null,
            },
            conception_method: {
                type: String,
                default: null,
            },
            pregnancy_conditions: {
                type: [String],
                default: [],
            },
            is_not_pragnant_yet: {
                type: Boolean,
                default: null,
            },
            delivery_date: {
                type: Date,
                default: null,
            },
            // True from the night the due-date job moves her to postpartum until she confirms
            // the real birth date. While true, `delivery_date` is still only her due date.
            delivery_date_estimated: {
                type: Boolean,
                default: false,
            },
            // When she tapped "My labour has started". Kept after the birth as history.
            labour_started_at: {
                type: Date,
                default: null,
            },
            delivery_type: {
                type: String,
                default: null,
            },
            delivery_outcome: {
                type: String,
                default: null,
            },
            // Asked of postpartum mothers only, so null is a normal value here — it
            // means "never asked", not "no answer". See IUser.onboarding_data.
            feeding_method: {
                type: String,
                default: null,
            },
            past_medications: {
                type: [String],
                default: [],
            },
            current_medications: {
                type: [String],
                default: [],
            },
            tobacco_use: {
                type: String,
                default: null,
            },
            alcohol_use: {
                type: String,
                default: null,
            },
            social_support: {
                type: String,
                default: null,
            },
            parity: {
                type: String,
                default: null,
            },
            care_model: {
                type: String,
                enum: [...Object.values(ECareModel), null],
                default: null,
            },
            // update-user-data writes without running validators, so the range is
            // also checked in UserController.updateUserData.
            height_cm: {
                type: Number,
                min: 100,
                max: 220,
                default: null,
            },
            abha_status: {
                type: String,
                enum: [...Object.values(EAbhaStatus), null],
                default: null,
            },
            abha_capture_method: {
                type: String,
                enum: [...Object.values(EAbhaCaptureMethod), null],
                default: null,
            },
            // Encrypted with field-encryption.service. `select: false` keeps it out of
            // every read that does not ask for it by name, including API responses.
            abha_number: {
                type: String,
                default: null,
                select: false,
            },
            abha_number_last4: {
                type: String,
                default: null,
            },
            abha_record_id: {
                type: Schema.Types.ObjectId,
                ref: "health_records",
                default: null,
            },
            care_facility: {
                type: String,
                trim: true,
                maxlength: CARE_FACILITY_MAX_LENGTH,
                default: null,
            },
            health_history: {
                type: [String],
                default: [],
            },
            pregnancies_count: {
                type: Number,
                min: PREGNANCIES_BOUNDS.min,
                max: PREGNANCIES_BOUNDS.max,
                default: null,
            },
            living_children_count: {
                type: Number,
                min: LIVING_CHILDREN_BOUNDS.min,
                max: LIVING_CHILDREN_BOUNDS.max,
                default: null,
            },
            // Derived by deriveRiskFlags. `previous_loss` is a quiet signal the PRD says
            // to store and never show, so none of this leaves the server by default.
            risk_flags: {
                type: new Schema(
                    {
                        prior_gdm: Boolean,
                        pregnancy_hypertension: Boolean,
                        anaemia_history: Boolean,
                        previous_loss: Boolean,
                        age_risk: Boolean,
                        high_parity: Boolean,
                    },
                    { _id: false },
                ),
                default: null,
                select: false,
            },
            onboarded_at: {
                type: Date,
                default: null,
            },
        },
        // Denormalized read snapshot of the user's current `subscriptions` row, so the
        // hot path never joins. SubscriptionService is the only writer. Not the source
        // of truth — EntitlementService.resolveTier re-derives the tier from the dates,
        // so a stale snapshot can never grant access the user no longer has.
        subscription: {
            tier: {
                type: String,
                enum: Object.values(ESubscriptionTier),
                default: ESubscriptionTier.FREE,
            },
            status: {
                type: String,
                enum: [...Object.values(ESubscriptionStatus), null],
                default: null,
            },
            planCode: {
                type: String,
                enum: [...Object.values(EPlanCode), null],
                default: null,
            },
            subscription_id: {
                type: Schema.Types.ObjectId,
                ref: "subscriptions",
                default: null,
            },
            billingMode: {
                type: String,
                enum: [...Object.values(EBillingMode), null],
                default: null,
            },
            trialEndAt: {
                type: Date,
                default: null,
            },
            currentPeriodEnd: {
                type: Date,
                default: null,
            },
            // A trial is once per user, forever. Never reset — not on expiry, not on
            // cancellation, not on re-subscribe.
            hasUsedTrial: {
                type: Boolean,
                default: false,
            },
        },
        // Who this user has blocked in Viva Club. Filtering is one-directional in intent
        // but applied both ways on read: a blocked user must also stop seeing the
        // blocker, or blocking someone who is harassing you just hides the evidence
        // from you while leaving them a clear view.
        blockedUsers: {
            type: [{ type: Schema.Types.ObjectId, ref: "users" }],
            default: [],
        },
        // Set by a reviewer from the moderation queue. Bars posting and commenting and
        // nothing else — a banned user keeps their check-ins, consultations and chat,
        // because those are health services, not a community privilege.
        communityBanned: {
            type: Boolean,
            default: false,
        },
        consents: {
            type: [
                {
                    type: {
                        type: String,
                        enum: ["privacy_policy", "terms_of_use", "community_guidelines"],
                    },
                    version: String,
                    acceptedAt: {
                        type: Date,
                        default: Date.now,
                    },
                },
            ],
            default: [],
        },
        // Mood checks from the chat (Clinician Rule A5: PHQ-2, then EPDS). Scores and
        // outcome only, never her answers. The chatbot reads the latest date so she is
        // not asked again within two weeks.
        mood_screenings: {
            type: [
                {
                    tool: { type: String, enum: ["PHQ-2", "EPDS"] },
                    score: Number,
                    outcome: {
                        type: String,
                        enum: ["support", "watch", "refer", "refer_anxiety", "self_harm"],
                    },
                    stage: { type: String, default: null },
                    anxiety_score: { type: Number, default: null },
                    self_harm: { type: Boolean, default: null },
                    phq2_score: { type: Number, default: null },
                    language: String,
                    version: String,
                    completed_at: { type: Date, default: Date.now },
                    _id: false,
                },
            ],
            default: [],
        },
    },
    {
        timestamps: true,
    },
);

// One administrator per email address. Partial rather than plain-unique, and scoped to
// the SUPER_ADMIN role: patients share the `email` field, many of them sit on null, and
// a unique index across all of them would reject the second such signup outright.
userSchema.index(
    { email: 1 },
    { unique: true, partialFilterExpression: { role: EUserRole.SUPER_ADMIN } },
);

userSchema.plugin(AutoIncrement, { inc_field: "user_id" });

export default userSchema;
