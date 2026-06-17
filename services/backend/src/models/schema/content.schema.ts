import { Schema } from "mongoose";
import { ContentBodyTypeEnum, IContent } from "../../types/content.types";
import { EUserCategory } from "../../types";

const contentSchema = new Schema<IContent>({
    featuredImage: {
        type: String,
        default: null,
        required: true,
    },
    featuredTitle: {
        type: String,
        default: null,
        required: true,
    },
    category: {
        type: String,
        enum: Object.values(EUserCategory),
        required: true,
        default: null,
    },
    validWeekStart: {
        type: Number,
        required: true,
    },
    validWeekEnd: {
        type: Number,
        required: true,
    },
    authors: {
        type: [Schema.Types.ObjectId],
        ref: "experts",
        required: false,
        default: [],
    },
    reviewers: {
        type: [Schema.Types.ObjectId],
        ref: "experts",
        required: false,
        default: [],
    },
    contentBody: [
        {
            contentType: {
                type: String,
                enum: Object.values(ContentBodyTypeEnum),
                required: true,
                default: null,
            },
            body: {
                type: String,
                required: true,
            },
        },
    ],
    // i18n bundles keyed by language code (e.g. "hi"). Holds only translatable
    // display content; fields missing here fall back to the base (English)
    // values. See utils/i18n/localizeContent.
    translations: { type: Schema.Types.Mixed, default: {} },
});

export default contentSchema;
