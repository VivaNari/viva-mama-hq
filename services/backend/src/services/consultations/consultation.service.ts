import { Schema } from "mongoose";
import { messages, notificationMessages } from "../../constants/messages";
import consultationModel from "../../models/consultation.model";
import { ICareManager } from "../../types/care-manager.types";
import {
    CallbackRequestStatusEnum,
    ConsultationTypeEnum,
    IConsultationRequest,
    IValidateCompleteConsultationParams,
    IValidateCompleteConsultationParamsError,
    IValidateRequestCallBackParams,
    IValidateRequestCallBackParamsError,
} from "../../types/consultation.types";
import { sendPushNotification } from "../../utils/sendPushNotification";
import BaseService from "../base.service";
import { CareManagerService } from "../care-manager/care-manager.service";
import { sendWhatsappMessageForCareManager } from "../getgabs/sendWhatsappMessageForCareManager";
import UserService from "../users/user.service";
import { creditService } from "../entitlements/credit.service";
import { entitlementService } from "../entitlements/entitlement.service";
import { ECapability } from "../entitlements/entitlement.config";
import { EDenialCode, EntitlementDeniedError } from "../entitlements/entitlement.errors";
import { subscriptionService } from "../subscription/subscription.service";
import {
    EConsultationPaymentMode,
    ECreditType,
    ESubscriptionTier,
} from "../../types/subscription.types";

export class ConsultationService extends BaseService<IConsultationRequest> {
    private userService: UserService;
    private careManagerService: CareManagerService;

    constructor() {
        super(consultationModel);
        this.userService = new UserService();
        this.careManagerService = new CareManagerService();
    }

    /**
     * The subscription a credit would be drawn from, and when it expires.
     *
     * Returns null when the user has no live subscription — which is every FREE and
     * TRIAL user, since credits are granted only on a paid activation.
     */
    private async getCreditContext(
        userId: string,
    ): Promise<{ subscriptionId: Schema.Types.ObjectId; expiresAt: Date } | null> {
        const subscription = await subscriptionService.getCurrent(userId);
        if (!subscription?.currentPeriodEnd) return null;

        return {
            subscriptionId: subscription._id,
            expiresAt: subscription.currentPeriodEnd,
        };
    }

    /**
     * Spend a credit against a consultation that has just been created.
     *
     * The consultation must exist first: its id backs the unique CONSUME index, which
     * is what makes a double-tapped "Book" spend one credit rather than two. If the
     * spend fails — no balance, or a race lost — the consultation is removed again, so
     * a booking never exists without the credit that paid for it.
     */
    private async spendCreditOrRollback(params: {
        userId: string;
        consultationId: Schema.Types.ObjectId;
        type: ECreditType;
        subscriptionId: Schema.Types.ObjectId;
        expiresAt: Date;
    }): Promise<Schema.Types.ObjectId> {
        try {
            const ledgerRow = await creditService.consume({
                userId: params.userId,
                subscriptionId: params.subscriptionId,
                type: params.type,
                consultationId: params.consultationId,
                expiresAt: params.expiresAt,
            });

            await consultationModel.updateOne(
                { _id: params.consultationId },
                {
                    $set: {
                        paymentMode: EConsultationPaymentMode.CREDIT,
                        credit_ledger_id: ledgerRow._id,
                    },
                },
            );

            return ledgerRow._id;
        } catch (error) {
            await consultationModel.deleteOne({ _id: params.consultationId });
            throw error;
        }
    }

    /**
     * Book an expert consultation using a credit, skipping the payment gateway.
     *
     * The paid flow (book-consultation-payment.service.ts) stays as-is and serves FREE
     * and TRIAL users, plus premium users who have run out of credits.
     */
    bookExpertWithCredit = async (
        userId: string,
        expertId: string,
        preferred_consultation_date: Date,
    ) => {
        const tier = await entitlementService.assertCapability(
            userId,
            ECapability.CONSULTATION_EXPERT,
        );

        const context = await this.getCreditContext(userId);
        if (!context) {
            // FREE and TRIAL have no credit bucket by construction — they are expected
            // to use the pay-per-session route instead.
            throw new EntitlementDeniedError(EDenialCode.NO_CREDITS, {
                capability: ECapability.CONSULTATION_EXPERT,
                tier,
                upsell: ESubscriptionTier.PREMIUM,
            });
        }

        const consultation = await this.create({
            userId: userId as unknown as Schema.Types.ObjectId,
            consultatorId: expertId as unknown as Schema.Types.ObjectId,
            consultationType: ConsultationTypeEnum.EXPERT,
            requestStatus: CallbackRequestStatusEnum.PENDING,
            preferred_consultation_date,
            paymentMode: null,
            credit_ledger_id: null,
        } as IConsultationRequest);

        await this.spendCreditOrRollback({
            userId,
            consultationId: (consultation as any)._id,
            type: ECreditType.EXPERT,
            subscriptionId: context.subscriptionId,
            expiresAt: context.expiresAt,
        });

        return consultation;
    };

    validateRequestCallBackParams = async (
        userId: string,
        consultatorId: string,
    ): Promise<IValidateRequestCallBackParams | IValidateRequestCallBackParamsError> => {
        const userInstance = await this.userService.findById({
            _id: userId,
        });

        if (!userInstance) {
            return {
                isValid: false,
                errorMessage: messages.USER_NOT_FOUND,
            };
        }

        const consultatorInstance = await this.careManagerService.findById({
            _id: consultatorId,
        });

        if (!consultatorInstance) {
            return {
                isValid: false,
                errorMessage: messages.CARE_MANAGER_NOT_FOUND,
            };
        }

        return {
            isValid: true,
            userInstance,
            consultatorInstance,
        };
    };

    requestCallback = async (
        userId: string,
        consultatorId: string,
        preferred_consultation_date: Date,
    ) => {
        const result = await this.validateRequestCallBackParams(userId, consultatorId);

        if (!result.isValid) {
            return {
                isValid: false,
                errorMessage: result.errorMessage,
            };
        }

        const { userInstance, consultatorInstance } = result;

        // Care-manager callbacks used to be free and unlimited for everyone. They are
        // now a premium credit: LOCKED below PREMIUM, and drawn from the CARE_MANAGER
        // bucket above it. This is the one route where a non-paying user loses
        // something they previously had.
        const tier = await entitlementService.assertCapability(
            userId,
            ECapability.CONSULTATION_CARE_MANAGER,
        );

        const context = await this.getCreditContext(userId);
        if (!context) {
            throw new EntitlementDeniedError(EDenialCode.NO_CREDITS, {
                capability: ECapability.CONSULTATION_CARE_MANAGER,
                tier,
                upsell: ESubscriptionTier.PREMIUM,
            });
        }

        const consultationPayload: IConsultationRequest = {
            userId: userId as unknown as Schema.Types.ObjectId,
            consultatorId: consultatorId as unknown as Schema.Types.ObjectId,
            consultationType: ConsultationTypeEnum.CARE_MANAGER,
            requestStatus: CallbackRequestStatusEnum.PENDING,
            preferred_consultation_date,
            // Filled in by spendCreditOrRollback once the credit is actually spent.
            paymentMode: null,
            credit_ledger_id: null,
        };

        const consultationInstance: IConsultationRequest = await this.create(consultationPayload);

        await this.spendCreditOrRollback({
            userId,
            consultationId: (consultationInstance as any)._id,
            type: ECreditType.CARE_MANAGER,
            subscriptionId: context.subscriptionId,
            expiresAt: context.expiresAt,
        });

        try {
            await sendWhatsappMessageForCareManager({
                to: (consultatorInstance as ICareManager).phoneNumber,
                careManagerName: (consultatorInstance as ICareManager).name,
                userId: userInstance._id.toString(),
                userEmailOrPhone: userInstance.email || userInstance.mobile_number || "",
                requestedAt: new Date().toLocaleString(),
            });
        } catch (err) {
            // WhatsApp notification is best-effort — a failure must not roll back a
            // booking that has already been paid for with a credit.
            console.error("WhatsApp notification failed (non-fatal)", err);
        }

        return consultationInstance;
    };

    validateCompleteConsultationParams = async (
        userId: string,
        consultationId: string,
    ): Promise<IValidateCompleteConsultationParamsError | IValidateCompleteConsultationParams> => {
        const userInstance = await this.userService.findById({
            _id: userId,
        });

        if (!userInstance) {
            return {
                isValid: false,
                errorMessage: messages.USER_NOT_FOUND,
            };
        }

        const consultationInstance = await this.findById({
            _id: consultationId,
        });

        if (!consultationInstance) {
            return {
                isValid: false,
                errorMessage: messages.CONSULTATION_NOT_FOUND,
            };
        }

        return {
            isValid: true,
            userInstance,
        };
    };

    completeConsultation = async (userId: string, consultationId: string) => {
        const validationResult = await this.validateCompleteConsultationParams(
            userId,
            consultationId,
        );

        if (!validationResult.isValid) {
            throw new Error(validationResult.errorMessage);
        }

        const { userInstance } = validationResult;

        const updatedConsultationInstance = await this.findByIdAndUpdate({
            _id: consultationId,
            payload: {
                requestStatus: CallbackRequestStatusEnum.COMPLETED,
            },
        });

        if (userInstance) {
            await sendPushNotification({
                token: userInstance.FCM_token,
                body: notificationMessages.NOTIFICATION_COMPLETE_NOTIFICATION_BODY,
                data: {
                    type: "CONSULTATION_COMPLETED",
                    consultationId: consultationId,
                },
                title: notificationMessages.NOTIFICATION_COMPLETE_NOTIFICATION_TITLE,
            });
        }

        return updatedConsultationInstance;
    };

    /**
     * Mark a consultation UNHANDLED and give the credit back.
     *
     * A credit paid for a consultation that never happened has to return, and it
     * returns as a new REFUND row rather than by deleting the CONSUME — the ledger is
     * append-only so the whole sequence stays auditable.
     *
     * Idempotent: `credit_ledger_id` is cleared as part of the same update, so a second
     * call finds nothing to refund and cannot mint a credit out of nothing.
     */
    markUnhandled = async (consultationId: string) => {
        const consultation = await consultationModel.findById(consultationId);
        if (!consultation) {
            throw new Error(messages.CONSULTATION_NOT_FOUND);
        }

        const wasPaidWithCredit =
            consultation.paymentMode === EConsultationPaymentMode.CREDIT &&
            consultation.credit_ledger_id != null;

        const updated = await consultationModel.findOneAndUpdate(
            // Guarded on the ledger id still being present: two concurrent calls cannot
            // both pass this filter, so only one refund is ever issued.
            wasPaidWithCredit
                ? { _id: consultationId, credit_ledger_id: { $ne: null } }
                : { _id: consultationId },
            {
                $set: {
                    requestStatus: CallbackRequestStatusEnum.UNHANDLED,
                    ...(wasPaidWithCredit ? { credit_ledger_id: null } : {}),
                },
            },
            { new: true },
        );

        if (!updated || !wasPaidWithCredit) {
            return updated ?? consultation;
        }

        const subscription = await subscriptionService.getCurrent(consultation.userId);
        // Refund into the subscription that is live now. If the term has already ended
        // there is nothing meaningful to credit back to — the credits expired with it.
        if (subscription?.currentPeriodEnd) {
            await creditService.refund({
                userId: consultation.userId,
                subscriptionId: subscription._id,
                type:
                    consultation.consultationType === ConsultationTypeEnum.CARE_MANAGER
                        ? ECreditType.CARE_MANAGER
                        : ECreditType.EXPERT,
                consultationId: consultation._id,
                expiresAt: subscription.currentPeriodEnd,
            });
        }

        return updated;
    };
}
