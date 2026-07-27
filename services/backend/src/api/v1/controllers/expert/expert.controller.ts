import { NextFunction, Request, Response } from "express";
import { StatusCodes } from "http-status-codes";
import { messages } from "../../../../constants/messages";
import { ExpertService } from "../../../../services/expert/expert.service";
import { IExpert } from "../../../../types/expert.types";
import sendResponse from "../../../../utils/commonFunctions/sendResponse";
import UserModel from "../../../../models/user.model";
import { localizeExpert, localizeExperts } from "../../../../utils/i18n/localizeExpert";
import { resolveLanguage } from "../../../../utils/i18n/localizeFlowDefinition";

export class ExpertController {
    private expertService: ExpertService;
    constructor() {
        this.expertService = new ExpertService();
    }

    public getExperts = async (request: Request, response: Response, next: NextFunction) => {
        if (!request.user) {
            throw new Error(messages.USER_FETCH_FAILED);
        }
        try {
            const experts: IExpert[] = await this.expertService.find({
                filter: {
                    isActive: true,
                },
                populate: "category",
            });
            const user = await UserModel.findById(request.user._id);

            let filteredExperts = experts;
            if (user?.referred_by_expert_id) {
                const referredExpert = experts.find(
                    (e) => String(e._id) === String(user.referred_by_expert_id),
                );

                if (referredExpert) {
                    const referredCategory = String(referredExpert.category);
                    filteredExperts = experts.filter((e) => {
                        if (String(e._id) === String(user.referred_by_expert_id)) return true;
                        if (String(e.category) !== referredCategory) return true;
                        return false;
                    });
                }
            }

            const lang = resolveLanguage(request.query?.lang as string, user?.preferred_language);
            sendResponse({
                data: localizeExperts(filteredExperts, lang),
                statusCode: StatusCodes.OK,
                success: true,
                message: messages.EXPERT_FETCH_SUCCESS,
                response,
            });
        } catch (err) {
            next(err);
        }
    };

    createExpert = async (request: Request, response: Response, next: NextFunction) => {
        try {
            if (!request.user) {
                throw new Error(messages.USER_FETCH_FAILED);
            }

            const instance: IExpert = await this.expertService.create(request.body);
            sendResponse({
                data: instance,
                statusCode: StatusCodes.CREATED,
                success: true,
                message: messages.EXPERT_SAVED_SUCCESS,
                response,
            });
        } catch (err) {
            next(err);
        }
    };
    public getExpertById = async (request: Request, response: Response, next: NextFunction) => {
        if (!request.user) {
            throw new Error(messages.USER_FETCH_FAILED);
        }
        if (!request.params.id) {
            throw new Error(messages.EXPERT_FETCH_FAILED);
        }
        try {
            const expert: IExpert = (await this.expertService.findById({
                _id: request.params.id as string,
                populate: "category",
            })) as IExpert;
            const user = await UserModel.findById(request.user._id);
            const lang = resolveLanguage(request.query?.lang as string, user?.preferred_language);
            sendResponse({
                data: expert ? localizeExpert(expert, lang) : expert,
                statusCode: StatusCodes.OK,
                success: true,
                message: messages.EXPERT_FETCH_SUCCESS,
                response,
            });
        } catch (err) {
            next(err);
        }
    };
}
