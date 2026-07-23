import Joi from "joi";
import { IConsultationRequest } from "../../../../types/consultation.types";

const addConsultationRequestValidator = Joi.object<IConsultationRequest>({
    consultatorId: Joi.string().required(),
    preferred_consultation_date: Joi.date().required(),
});

/**
 * Booking with a credit takes no amount and no payment identifiers — the entitlement
 * layer decides whether the user can spend, and the ledger decides whether they have
 * anything to spend.
 */
export const bookWithCreditValidator = Joi.object({
    expertId: Joi.string().required(),
    preferred_consultation_date: Joi.date().required(),
}).unknown(false);

export default addConsultationRequestValidator;
