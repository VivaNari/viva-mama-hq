import { NextFunction, Request, Response } from "express";
import { StatusCodes } from "http-status-codes";
import { messages } from "../../../../constants/messages";
import { ConsultationService } from "../../../../services/consultations/consultation.service";
import { CallbackRequestStatusEnum } from "../../../../types/consultation.types";
import sendResponse from "../../../../utils/commonFunctions/sendResponse";
import { resolveLanguage } from "../../../../utils/i18n/localizeFlowDefinition";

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
