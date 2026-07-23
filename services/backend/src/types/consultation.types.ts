import { Schema } from "mongoose";
import { ICareManager } from "./care-manager.types";
import { IUser } from "./user.types";
import { EConsultationPaymentMode } from "./subscription.types";

export type CallbackRequestStatus = "PENDING" | "COMPLETED" | "UNHANDLED";

export enum CallbackRequestStatusEnum {
    PENDING = "PENDING",
    COMPLETED = "COMPLETED",
    UNHANDLED = "UNHANDLED",
}

export interface IConsultationRequest {
    userId: Schema.Types.ObjectId;
    consultatorId: Schema.Types.ObjectId;
    consultationType: ConsultationTypeEnum;
    requestStatus: CallbackRequestStatus;
    preferred_consultation_date: Date;
    /**
     * Whether a credit was spent or the user paid per session. Null means the booking
     * predates the credit system (the care-manager callback was free and ungated), so
     * there is no settlement to record — deliberately not defaulted to PAID, which
     * would misreport a free booking as a purchase.
     */
    paymentMode: EConsultationPaymentMode | null;
    /**
     * The CONSUME ledger row to reverse if this consultation ends up UNHANDLED.
     * Null for PAID bookings, which refund through the payment gateway instead.
     */
    credit_ledger_id: Schema.Types.ObjectId | null;
}

export enum ConsultationTypeEnum {
    CARE_MANAGER = "CARE_MANAGER",
    EXPERT = "EXPERT",
}

export type IValidateRequestCallBackParamsError = {
    isValid: false;
    errorMessage: string;
};
export type IValidateRequestCallBackParams = {
    isValid: true;
    userInstance: IUser;
    consultatorInstance: ICareManager;
};

export type IValidateCompleteConsultationParamsError = {
    isValid: false;
    errorMessage: string;
};
export type IValidateCompleteConsultationParams = {
    isValid: true;
    userInstance: IUser;
};
