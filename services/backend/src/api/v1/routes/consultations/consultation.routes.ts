import { Router } from "express";
import authMiddleware from "../../../../middlewares/authorization.middleware";
import requestValidator from "../../../../middlewares/requestValidator.middleware";
import { ConsultationController } from "../../controllers/consultations/consultation.controller";
import addConsultationRequestValidator, {
    bookWithCreditValidator,
    confirmMeetingTimeValidator,
} from "../../validators/consultations/consultation.validator";

const consultationRouter = Router();
const consultationController = new ConsultationController();

consultationRouter.post(
    "/callback-request",
    authMiddleware(),
    requestValidator(addConsultationRequestValidator),
    consultationController.requestCallback,
);
// Books an expert with a subscription credit instead of a payment. The paid route
// (consultation-orders/*) stays for FREE and TRIAL users and for premium users who
// have run out.
consultationRouter.post(
    "/consultations/book-with-credit",
    authMiddleware(),
    requestValidator(bookWithCreditValidator),
    consultationController.bookExpertWithCredit,
);
consultationRouter.put(
    "/admin/consultation/:id/completed",
    authMiddleware(),
    consultationController.completeConsultation,
);
consultationRouter.put(
    "/admin/consultation/:id/unhandled",
    authMiddleware(),
    consultationController.markUnhandled,
);
// Sets the exact 30-minute start agreed with the consultant. This is what unlocks the
// patient's Join button, five minutes ahead of the call.
consultationRouter.patch(
    "/admin/consultation/:id/confirm-time",
    authMiddleware(),
    requestValidator(confirmMeetingTimeValidator),
    consultationController.confirmMeetingTime,
);
consultationRouter.get(
    "/pending-consultations",
    authMiddleware(),
    consultationController.getPendingConsultations,
);

export default consultationRouter;
