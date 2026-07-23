import { Schema } from "mongoose";
import { ConsultationTypeEnum, IConsultationRequest } from "../../types/consultation.types";
import { generalSchemaOptions } from "../../constants/model";
import { EConsultationPaymentMode } from "../../types/subscription.types";

const consultationSchema = new Schema<IConsultationRequest>(
    {
        userId: { type: Schema.Types.ObjectId, ref: "users", required: true },
        consultationType: {
            type: String,
            enum: Object.values(ConsultationTypeEnum),
            required: true,
        },
        consultatorId: {
            type: Schema.Types.ObjectId,
            required: true,
            ref: function (this: IConsultationRequest) {
                if (this.consultationType === ConsultationTypeEnum.CARE_MANAGER)
                    return "care_managers";
                return "experts";
            },
        },
        requestStatus: {
            type: String,
            enum: ["PENDING", "COMPLETED", "UNHANDLED"],
            default: null,
        },
        preferred_consultation_date: {
            type: Date,
            required: true,
        },
        // Null until a booking route sets it explicitly. See IConsultationRequest.
        paymentMode: {
            type: String,
            enum: [...Object.values(EConsultationPaymentMode), null],
            default: null,
        },
        // Refunding on UNHANDLED needs to know which ledger row to reverse.
        credit_ledger_id: {
            type: Schema.Types.ObjectId,
            ref: "consultation_credits",
            default: null,
        },
    },
    generalSchemaOptions,
);

export default consultationSchema;
