import { NextFunction, Request, Response } from "express";
import { ContentService } from "../../../../services/contents/content.service";
import { IContent } from "../../../../types/content.types";
import sendResponse from "../../../../utils/commonFunctions/sendResponse";
import { StatusCodes } from "http-status-codes";
import { messages } from "../../../../constants/messages";
import UserModel from "../../../../models/user.model";
import { IUser } from "../../../../types";
import { ProductService } from "../../../../services/products/product.service";
import { IProduct } from "../../../../types/products.types";
import { localizeProducts } from "../../../../utils/i18n/localizeProduct";
import { resolveLanguage } from "../../../../utils/i18n/localizeFlowDefinition";

export class ProductController {
    private productService: ProductService;
    constructor() {
        this.productService = new ProductService();
    }

    public getProducts = async (request: Request, response: Response, next: NextFunction) => {
        if (!request.user) {
            throw new Error(messages.USER_FETCH_FAILED);
        }
        const user = (await UserModel.findById(request.user._id)) as IUser;
        try {
            const products: IProduct[] = await this.productService.find({
                filter: {
                    userCategory: user.user_category,
                    validWeekStart: { $lte: user.current_weekdays.weeks },
                    validWeekEnd: { $gte: user.current_weekdays.weeks },
                },
            });
            const lang = resolveLanguage(
                request.query?.lang as string,
                user.preferred_language,
            );
            response.set({
                "Cache-Control": "no-store, no-cache, must-revalidate",
                Pragma: "no-cache",
                Expires: "0",
            });
            sendResponse({
                data: localizeProducts(products, lang),
                statusCode: StatusCodes.OK,
                success: true,
                message: messages.PRODUCT_FETCH_SUCCESS,
                response,
            });
        } catch (err) {
            next(err);
        }
    };

    createProduct = async (request: Request, response: Response, next: NextFunction) => {
        try {
            if (!request.user) {
                throw new Error(messages.USER_FETCH_FAILED);
            }

            const instance: IProduct = await this.productService.create(request.body);
            sendResponse({
                data: instance,
                statusCode: StatusCodes.CREATED,
                success: true,
                message: messages.PRODUCT_SAVED_SUCCESS,
                response,
            });
        } catch (err) {
            next(err);
        }
    };

    getProductById = async (request: Request, response: Response, next: NextFunction) => {
        try {
            const products = await this.productService.find({ filter: { _id: request.params.id } });
            const user = request.user
                ? await UserModel.findById(request.user._id)
                : null;
            const lang = resolveLanguage(
                request.query?.lang as string,
                user?.preferred_language,
            );
            sendResponse({
                data: localizeProducts(products, lang),
                statusCode: StatusCodes.OK,
                success: true,
                message: messages.PRODUCT_FETCH_SUCCESS,
                response,
            });
        } catch (err) {
            next(err);
        }
    };
}
