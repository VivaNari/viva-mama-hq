import { Schema } from "mongoose";
import { generalSchemaOptions } from "../../constants/model";
import { IExpert } from "../../types/expert.types";

const expertSchema: Schema<IExpert> = new Schema<IExpert>(
    {
        name: {
            type: String,
            required: true,
        },
        speciality: {
            type: String,
            required: true,
        },
        category: {
            type: Schema.Types.ObjectId,
            ref: "expert_categories",
            required: true,
        },
        referralCode: {
            type: String,
            sparse: true,
            unique: true,
            default: null,
        },
        qualification: {
            type: String,
            required: false,
            default: null,
        },
        yearsOfExperience: {
            type: Number,
            required: true,
        },
        bio: {
            type: String,
            required: false,
            default: null,
        },
        photograph: {
            type: String,
            required: true,
        },
        remuneration: {
            type: Number,
            required: true,
        },
        // See IExpert.is_empanelled_expert — credits are spendable only on the panel.
        // Defaults to false so an expert added without thinking about it is off-panel.
        is_empanelled_expert: {
            type: Boolean,
            required: true,
            default: false,
        },
        isActive: {
            type: Boolean,
            required: true,
            default: true,
        },
        // Booking-notification recipient. See IExpert.contactWhatsappNumber — null falls
        // back to the coordinator constant so a newly seeded expert is never unreachable.
        contactWhatsappNumber: {
            type: String,
            required: false,
            default: null,
        },
        // i18n bundles keyed by language code (e.g. "hi"). Holds only
        // translatable display strings; fields/keys missing here fall back to
        // the base (English) values. See utils/i18n/localizeExpert.
        translations: { type: Schema.Types.Mixed, default: {} },
    },
    generalSchemaOptions,
);

export default expertSchema;
