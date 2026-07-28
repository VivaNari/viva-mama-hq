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
import {
    JOIN_UNLOCK_LEAD_MINUTES,
    JOIN_WINDOW_GRACE_MINUTES,
    isSlotBookable,
    startOfIstDay,
} from "../../../../constants/consultation-slots";

export class ConsultationController {
    private consultationService: ConsultationService;

    constructor() {
        this.consultationService = new ConsultationService();
    }

    requestCallback = async (request: Request, response: Response, next: NextFunction) => {
        try {
            const { consultatorId, preferred_consultation_date, preferred_slot } = request.body;
            const userId = request.user._id;

            // Re-checked server-side: the app greys out slots that are too close, but a
            // stale screen or a hand-made request would otherwise book into the past.
            if (!isSlotBookable(new Date(preferred_consultation_date), preferred_slot)) {
                return sendResponse({
                    data: {},
                    statusCode: StatusCodes.BAD_REQUEST,
                    success: false,
                    message: messages.SLOT_NO_LONGER_BOOKABLE,
                    response,
                });
            }

            const result = await this.consultationService.requestCallback(
                userId,
                consultatorId,
                preferred_consultation_date,
                preferred_slot,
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
            const { expertId, preferred_consultation_date, preferred_slot } = request.body;
            const userId = request.user._id;

            if (!isSlotBookable(new Date(preferred_consultation_date), preferred_slot)) {
                return sendResponse({
                    data: {},
                    statusCode: StatusCodes.BAD_REQUEST,
                    success: false,
                    message: messages.SLOT_NO_LONGER_BOOKABLE,
                    response,
                });
            }

            const result = await this.consultationService.bookExpertWithCredit(
                userId,
                expertId,
                preferred_consultation_date,
                preferred_slot,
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

            const now = new Date();
            // A booking stays on the dashboard until its date has passed — or, once a
            // time is confirmed, until the call window closes. Without the second clause
            // a consultation confirmed for 10:30 AM would vanish from the banner at
            // midnight that morning, taking the Join button with it.
            const graceCutoff = new Date(now.getTime() - JOIN_WINDOW_GRACE_MINUTES * 60_000);
            // IST midnight, not the server's. See startOfIstDay.
            const startOfToday = startOfIstDay(now);

            const instances = await this.consultationService.find({
                filter: {
                    userId: request.user._id,
                    requestStatus: CallbackRequestStatusEnum.PENDING,
                    $or: [
                        { preferred_consultation_date: { $gte: startOfToday } },
                        { meeting_confirmed_at: { $gte: graceCutoff } },
                    ],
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
                    // The coordinator's routing number is internal. It rides along on the
                    // populated document and must not reach a patient's device.
                    delete consultator.contactWhatsappNumber;
                    delete consultator.phoneNumber;
                    delete consultator.email;
                }

                // Unlock maths is done here rather than on the client so the app never
                // has to reason about timezones — it just compares two instants.
                const confirmedAt: Date | null = obj.meeting_confirmed_at ?? null;
                const joinUnlocksAt = confirmedAt
                    ? new Date(confirmedAt.getTime() - JOIN_UNLOCK_LEAD_MINUTES * 60_000)
                    : null;
                const joinClosesAt = confirmedAt
                    ? new Date(confirmedAt.getTime() + JOIN_WINDOW_GRACE_MINUTES * 60_000)
                    : null;

                return {
                    ...obj,
                    joinUnlocksAt,
                    canJoinNow: Boolean(
                        obj.meeting_link &&
                        joinUnlocksAt &&
                        joinClosesAt &&
                        now >= joinUnlocksAt &&
                        now <= joinClosesAt,
                    ),
                };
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

    /**
     * PATCH /admin/consultation/:id/confirm-time
     *
     * Records the exact 30-minute start the coordinator agreed with the consultant, which
     * is what unlocks the patient's Join button. Manual for now — there is no admin UI.
     */
    confirmMeetingTime = async (request: Request, response: Response, next: NextFunction) => {
        try {
            const { id } = request.params;
            const { confirmedAt } = request.body;

            if (!id) {
                throw new Error(messages.CONSULTATION_ID_NOT_PROVIDED);
            }

            const result = await this.consultationService.confirmMeetingTime(
                id,
                new Date(confirmedAt),
            );

            sendResponse({
                data: result,
                statusCode: StatusCodes.OK,
                success: true,
                message: messages.CONSULTATION_TIME_CONFIRMED_SUCCESS,
                response,
            });
        } catch (err) {
            next(err);
        }
    };
}
