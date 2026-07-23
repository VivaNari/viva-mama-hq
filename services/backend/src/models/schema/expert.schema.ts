import { Schema } from "mongoose";
import { generalSchemaOptions } from "../../constants/model";
import { EExpertCategory, IExpert } from "../../types/expert.types";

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
            type: String,
            enum: Object.values(EExpertCategory),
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
        isActive: {
            type: Boolean,
            required: true,
            default: true,
        },
        // i18n bundles keyed by language code (e.g. "hi"). Holds only
        // translatable display strings; fields/keys missing here fall back to
        // the base (English) values. See utils/i18n/localizeExpert.
        translations: { type: Schema.Types.Mixed, default: {} },
    },
    generalSchemaOptions,
);

export default expertSchema;
