import { NextFunction, Request, Response } from "express";
import { StatusCodes } from "http-status-codes";
import { messages } from "../../../../constants/messages";
import { ConsultationService } from "../../../../services/consultations/consultation.service";
import { CallbackRequestStatusEnum } from "../../../../types/consultation.types";
import sendResponse from "../../../../utils/commonFunctions/sendResponse";
import { resolveLanguage } from "../../../../utils/i18n/localizeFlowDefinition";
import { isEntitlementDenied, sendDenial } from "../../../../middlewares/entitlement.middleware";
import { InsufficientCreditsError } from "../../../../services/entitlements/credit.service";
import {
    EDenialCode,
    EntitlementDeniedError,
} from "../../../../services/entitlements/entitlement.errors";
import { ECapability } from "../../../../services/entitlements/entitlement.config";
import { ESubscriptionTier } from "../../../../types/subscription.types";

export class ConsultationController {
    private consultationService: ConsultationService;

    constructor() {
        this.consultationService = new ConsultationService();
    }

    requestCallback = async (request: Request, response: Response, next: NextFunction) => {
        try {
            const { consultatorId, preferred_consultation_date } = request.body;
            const userId = request.user._id;

            const result = await this.consultationService.requestCallback(
                userId,
                consultatorId,
                preferred_consultation_date,
            );

            sendResponse({
                data: result,
                statusCode: StatusCodes.CREATED,
                success: true,
                message: messages.CONSULTATION_SAVED_SUCCESS,
                response,
            });
        } catch (err) {
            // Credit refusals are paywall responses, not faults.
            if (isEntitlementDenied(err)) return sendDenial(err, response);
            next(err);
        }
    };

    /**
     * POST /consultations/book-with-credit
     *
     * Books an expert using a subscription credit, bypassing Razorpay entirely.
     * Answers 402 NO_CREDITS for FREE and TRIAL, who have no bucket by construction and
     * are expected to use the pay-per-session route.
     */
    bookExpertWithCredit = async (request: Request, response: Response, next: NextFunction) => {
        try {
            const { expertId, preferred_consultation_date } = request.body;
            const userId = request.user._id;

            const result = await this.consultationService.bookExpertWithCredit(
                userId,
                expertId,
                preferred_consultation_date,
            );

            sendResponse({
                data: result,
                statusCode: StatusCodes.CREATED,
                success: true,
                message: messages.CONSULTATION_SAVED_SUCCESS,
                response,
            });
        } catch (err) {
            if (isEntitlementDenied(err)) return sendDenial(err, response);
            if (err instanceof InsufficientCreditsError) {
                return sendDenial(
                    new EntitlementDeniedError(EDenialCode.NO_CREDITS, {
                        capability: ECapability.CONSULTATION_EXPERT,
                        tier: ESubscriptionTier.PREMIUM,
                        upsell: ESubscriptionTier.PREMIUM,
                    }),
                    response,
                );
            }
            next(err);
        }
    };

    /** PUT /admin/consultation/:id/unhandled — marks it unhandled and refunds the credit. */
    markUnhandled = async (request: Request, response: Response, next: NextFunction) => {
        try {
            const { id } = request.params;
            if (!id) {
                throw new Error(messages.CONSULTATION_ID_NOT_PROVIDED);
            }

            const result = await this.consultationService.markUnhandled(id);

            sendResponse({
                data: result,
                statusCode: StatusCodes.OK,
                success: true,
                message: messages.CONSULTATION_COMPLETED_SUCCESS,
                response,
            });
        } catch (err) {
            next(err);
        }
    };

    completeConsultation = async (request: Request, response: Response, next: NextFunction) => {
        try {
            const userId = request.user._id;
            const id = request.params.id as string;
            if (!id) {
                throw new Error(messages.CONSULTATION_ID_NOT_PROVIDED);
            }
            const consultationInstance = await this.consultationService.completeConsultation(
                userId,
                id,
            );

            sendResponse({
                data: consultationInstance,
                statusCode: StatusCodes.OK,
                success: true,
                message: messages.CONSULTATION_COMPLETED_SUCCESS,
                response,
            });
        } catch (err) {
            next(err);
        }
    };

    getPendingConsultations = async (request: Request, response: Response, next: NextFunction) => {
        try {
            if (!request.user) {
                throw new Error(messages.USER_FETCH_FAILED);
            }
            const instances = await this.consultationService.find({
                filter: {
                    userId: request.user._id,
                    requestStatus: CallbackRequestStatusEnum.PENDING,
                },
                sort: { createdAt: -1 },
                populate: "consultatorId",
            });

            // Localize the consultator's name (care manager or expert) and strip
            // the internal `translations` blob before sending.
            const lang = resolveLanguage(
                request.query.lang,
                (request.user as any)?.preferred_language,
            );
            const localized = instances.map((inst: any) => {
                const obj = typeof inst.toObject === "function" ? inst.toObject() : inst;
                const consultator = obj.consultatorId;
                if (consultator && typeof consultator === "object") {
                    const localizedName = consultator.translations?.[lang]?.name;
                    if (localizedName) consultator.name = localizedName;
                    delete consultator.translations;
                }
                return obj;
            });

            sendResponse({
                data: localized,
                statusCode: StatusCodes.OK,
                success: true,
                message: messages.CONSULTATION_FETCHED_SUCCESS,
                response,
            });
        } catch (err) {
            next(err);
        }
    };
}
