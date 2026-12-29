import { ANC_CHECKS, PNC_CHECKS } from "@vivamama/care-schedules";
import Joi from "joi";

import {
    APPEND_LOG_TYPES,
    DAILY_LOG_TYPES,
    LOG_SOURCES,
    MEAL_FOODS,
    MEAL_TIMES,
    MEDICINE_FREQUENCIES,
    MEDICINE_PRESETS,
    PUMPING_SIDES,
    SUGAR_TIMINGS,
    TAppendLogType,
    TDailyLogType,
} from "../../../../types/mother-log.types";
import { REMINDER_CATEGORIES, REMINDER_FREQUENCIES } from "../../../../types/reminder.types";
import { DIAPER_KINDS } from "../../../../types/diaper-log.types";
import { DELIVERY_METHODS, FEED_SIDES, MILK_SOURCES } from "../../../../types/feeding-log.types";

/** Her baby's logs proposed from chat (BUG-016), saved to the baby's own log screens. */
export const BABY_LOG_TYPES = ["diaper", "baby_feed", "vaccine", "baby_growth"] as const;
export type TBabyLogType = (typeof BABY_LOG_TYPES)[number];

/** Vaccine families the chatbot names; the backend picks the dose (chat-log-proposal.service). */
export const VACCINE_FAMILIES = [
    "bcg",
    "opv",
    "hepatitis_b",
    "hepatitis_a",
    "pentavalent",
    "rotavirus",
    "pcv",
    "ipv",
    "mmr",
    "mr",
    "je",
    "vitamin_a",
    "dpt",
    "hib",
    "influenza",
    "varicella",
] as const;

/**
 * The same rules as the baby log screens' own validators (diaper-log, feeding-log,
 * vaccination-log, growth-log), minus the child and the time: the child is resolved
 * from her children and the time is when she says yes.
 */
const BABY_FIELD_SCHEMAS: Record<TBabyLogType, Joi.ObjectSchema> = {
    diaper: Joi.object({
        kind: Joi.string()
            .valid(...DIAPER_KINDS)
            .required(),
        count: Joi.number().integer().min(1).max(10).default(1),
    }),
    baby_feed: Joi.object({
        milkSource: Joi.string()
            .valid(...MILK_SOURCES)
            .required(),
        deliveryMethod: Joi.string().valid(...DELIVERY_METHODS),
        side: Joi.when("deliveryMethod", {
            is: "direct",
            then: Joi.string()
                .valid(...FEED_SIDES)
                .required(),
            otherwise: Joi.forbidden(),
        }),
        minutes: Joi.when("deliveryMethod", {
            is: "direct",
            then: Joi.number().integer().min(1).max(180).required(),
            otherwise: Joi.forbidden(),
        }),
        ml: Joi.when("deliveryMethod", {
            is: "direct",
            then: Joi.forbidden(),
            otherwise: Joi.number().integer().min(1).max(500).required(),
        }),
    }),
    vaccine: Joi.object({
        visit: Joi.object({
            unit: Joi.string().valid("birth", "week", "month").required(),
            n: Joi.when("unit", {
                is: "birth",
                then: Joi.forbidden(),
                otherwise: Joi.number().integer().min(0).max(60).required(),
            }),
        }),
        vaccines: Joi.array()
            .items(
                Joi.object({
                    family: Joi.string()
                        .valid(...VACCINE_FAMILIES)
                        .required(),
                    dose: Joi.number().integer().min(1).max(5),
                }),
            )
            .min(1)
            .max(10),
    }).or("visit", "vaccines"),
    baby_growth: Joi.object({
        weight_kg: Joi.number().min(0.5).max(30),
        length_cm: Joi.number().min(30).max(130),
        head_circumference_cm: Joi.number().min(20).max(65),
    }).or("weight_kg", "length_cm", "head_circumference_cm"),
};

/**
 * Mother log request validation.
 *
 * Every log type shares one endpoint, so `fields` is validated against the shape its
 * `logType` names. Ranges follow the "Data fields & ranges" tab of the 1000-day master
 * schedule: they catch a typo (a BP of 1300), not a clinical judgement, so a genuinely
 * high reading inside the range is always accepted.
 *
 * Objects reject unknown keys (Joi's default), so a client sending `ml` on a BP reading
 * gets a 400 rather than a stored field nobody reads.
 */

const integer = (min: number, max: number) => Joi.number().integer().min(min).max(max).required();
const decimal = (min: number, max: number) => Joi.number().min(min).max(max).required();

const FIELD_SCHEMAS: Record<TAppendLogType | TDailyLogType, Joi.ObjectSchema> = {
    bp: Joi.object({ systolic: integer(60, 250), diastolic: integer(40, 150) }),
    sugar: Joi.object({
        value: integer(20, 500),
        timing: Joi.string()
            .valid(...SUGAR_TIMINGS)
            .required(),
    }),
    weight: Joi.object({ weightKg: decimal(30, 200) }),
    hb: Joi.object({ value: decimal(2, 20) }),
    temperature: Joi.object({ valueF: decimal(90, 110) }),
    urine_protein: Joi.object({ value: integer(0, 4) }),
    fetal_heart_rate: Joi.object({ bpm: integer(60, 220) }),
    pumping: Joi.object({
        side: Joi.string()
            .valid(...PUMPING_SIDES)
            .required(),
        minutes: integer(1, 120),
        ml: integer(0, 500),
    }),
    meal: Joi.object({
        mealTime: Joi.string()
            .valid(...MEAL_TIMES)
            .required(),
        foods: Joi.array()
            .items(Joi.string().valid(...MEAL_FOODS))
            .unique()
            .min(1)
            .required(),
    }),
    anc_visit: Joi.object({
        checks: Joi.array()
            .items(Joi.string().valid(...ANC_CHECKS))
            .unique()
            .min(1)
            .required(),
    }),
    pnc_visit: Joi.object({
        checks: Joi.array()
            .items(Joi.string().valid(...PNC_CHECKS))
            .unique()
            .min(1)
            .required(),
    }),
    water: Joi.object({ glasses: integer(0, 30) }),
    kicks: Joi.object({ count: integer(0, 200) }),
};

const fieldsFor = (types: readonly (TAppendLogType | TDailyLogType)[]) =>
    Joi.alternatives()
        .conditional("logType", {
            switch: types.map((type) => ({ is: type, then: FIELD_SCHEMAS[type] })),
        })
        .required();

/** POST /mother-logs: one appended entry. */
export const motherLogCreateValidator = Joi.object({
    logType: Joi.string()
        .valid(...APPEND_LOG_TYPES)
        .required(),
    fields: fieldsFor(APPEND_LOG_TYPES),
    // Joi's ISO mode, so "2026-10-27T03:10:00.000Z" is accepted and "today" is not.
    // Omitted means now.
    loggedAt: Joi.date().iso(),
    source: Joi.string().valid(...LOG_SOURCES),
});

/** PUT /mother-logs/daily: today's running total for a tap counter. */
export const motherLogDailyValidator = Joi.object({
    logType: Joi.string()
        .valid(...DAILY_LOG_TYPES)
        .required(),
    fields: fieldsFor(DAILY_LOG_TYPES),
    source: Joi.string().valid(...LOG_SOURCES),
});

/**
 * A reminder's fields, shared by POST /mother-reminders and reminders Viva proposes in
 * chat. Repeating reminders start today (set by the server); `endWeeks` absent or null
 * means ongoing. A one-time reminder takes a `date` instead (default today).
 */
export const reminderFieldsSchema = Joi.object({
    category: Joi.string()
        .valid(...REMINDER_CATEGORIES)
        .required(),
    detail: Joi.when("category", {
        is: "other",
        then: Joi.string().trim().min(1).max(80).required(),
        otherwise: Joi.forbidden(),
    }),
    time: Joi.string()
        .pattern(/^([01]\d|2[0-3]):[0-5]\d$/)
        .required(),
    frequency: Joi.string()
        .valid(...REMINDER_FREQUENCIES)
        .required(),
    weekdays: Joi.when("frequency", {
        is: "custom",
        then: Joi.array().items(Joi.number().integer().min(0).max(6)).min(1).max(7).required(),
        otherwise: Joi.forbidden(),
    }),
    date: Joi.when("frequency", {
        is: "once",
        then: Joi.string().pattern(/^\d{4}-\d{2}-\d{2}$/),
        otherwise: Joi.forbidden(),
    }),
    endWeeks: Joi.when("frequency", {
        is: "once",
        then: Joi.forbidden(),
        otherwise: Joi.number().integer().min(1).max(52).allow(null),
    }),
});

/**
 * A log the chatbot read out of her message, before it becomes a confirm card.
 *
 * The chatbot mirrors these shapes, but this server owns them: every proposal is held
 * to the same per-type fields as a manual entry, and one that fails is dropped rather
 * than shown to her.
 */
export const chatLogProposalValidator = Joi.object({
    logType: Joi.string()
        .valid(...APPEND_LOG_TYPES, ...DAILY_LOG_TYPES, ...BABY_LOG_TYPES, "medicine_dose", "reminder")
        .required(),
    fields: Joi.alternatives()
        .conditional("logType", {
            switch: [
                ...[...APPEND_LOG_TYPES, ...DAILY_LOG_TYPES].map((type) => ({
                    is: type,
                    then: FIELD_SCHEMAS[type],
                })),
                { is: "medicine_dose", then: Joi.object({}) },
                // Not a log: a reminder she asked Viva to set, created on her Yes.
                { is: "reminder", then: reminderFieldsSchema },
                ...BABY_LOG_TYPES.map((type) => ({ is: type, then: BABY_FIELD_SCHEMAS[type] })),
            ],
        })
        .required(),
    mode: Joi.when("logType", {
        is: Joi.valid(...DAILY_LOG_TYPES),
        then: Joi.string().valid("add", "set").default("add"),
        otherwise: Joi.forbidden(),
    }),
    // Baby logs: the child's name as the chatbot resolved it from her profile; a hint only.
    childName: Joi.when("logType", {
        is: Joi.valid(...BABY_LOG_TYPES),
        then: Joi.string().trim().min(1).max(40),
        otherwise: Joi.forbidden(),
    }),
    medicineRef: Joi.when("logType", {
        is: "medicine_dose",
        then: Joi.object({
            presetKey: Joi.string().valid(...MEDICINE_PRESETS),
            name: Joi.string().trim().min(1).max(60),
        })
            .xor("presetKey", "name")
            .required(),
        otherwise: Joi.forbidden(),
    }),
});

/** POST /chat/log-proposals/confirm: her Yes or No on one item of a confirm card. */
export const chatLogConfirmValidator = Joi.object({
    messageId: Joi.string().hex().length(24).required(),
    proposalId: Joi.string().hex().length(24).required(),
    accept: Joi.boolean().required(),
});

/** PUT /mother-logs/anc-schedule/:itemId and /mother-logs/pnc-schedule/:itemId */
export const careScheduleItemValidator = Joi.object({
    // Older app builds send done; newer ones a status (BUG-029: "missed").
    done: Joi.boolean(),
    status: Joi.string().valid("done", "missed", "none"),
}).xor("done", "status");

/** POST /mother-medicines: a preset or a name she typed, never both. */
export const motherMedicineCreateValidator = Joi.object({
    presetKey: Joi.string().valid(...MEDICINE_PRESETS),
    name: Joi.string().trim().min(1).max(60),
    frequency: Joi.string()
        .valid(...MEDICINE_FREQUENCIES)
        .required(),
}).xor("presetKey", "name");

/** PUT /mother-medicines/:id/taken */
export const motherMedicineTakenValidator = Joi.object({
    taken: Joi.boolean().required(),
    source: Joi.string().valid(...LOG_SOURCES),
});

/** POST /mother-reminders */
export const motherReminderCreateValidator = reminderFieldsSchema;
