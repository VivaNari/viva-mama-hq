import { Router } from "express";
import adminAuthMiddleware from "../../../../middlewares/adminAuthorization.middleware";
import requestValidator from "../../../../middlewares/requestValidator.middleware";
import { AdminController } from "../../controllers/admin/admin.controller";
import { adminLoginValidator } from "../../validators/admin/admin.validator";
import { confirmMeetingTimeValidator } from "../../validators/consultations/consultation.validator";
import { actionReportValidator } from "../../validators/vivaClub/moderation.validator";

/**
 * Mounted at `/api/v1/admin` in app.ts, so every path here is relative to that.
 *
 * Everything except login sits behind `adminAuthMiddleware`, which demands a
 * SUPER_ADMIN role claim *and* re-checks the role in the database — an ordinary
 * patient's token is signed with the same secret and would otherwise pass.
 */
const adminRouter = Router();
const adminController = new AdminController();

adminRouter.post("/auth/login", requestValidator(adminLoginValidator), adminController.login);
adminRouter.get("/auth/me", adminAuthMiddleware, adminController.getProfile);

adminRouter.get("/consultations", adminAuthMiddleware, adminController.listConsultations);

// Sets the exact 30-minute start agreed with the consultant. This is what unlocks the
// patient's Join button, five minutes ahead of the call.
adminRouter.patch(
    "/consultations/:id/confirm-time",
    adminAuthMiddleware,
    requestValidator(confirmMeetingTimeValidator),
    adminController.confirmMeetingTime,
);
adminRouter.put(
    "/consultations/:id/completed",
    adminAuthMiddleware,
    adminController.completeConsultation,
);
adminRouter.put("/consultations/:id/unhandled", adminAuthMiddleware, adminController.markUnhandled);

// ── Moderation queue ────────────────────────────────────────────────────────────
// The half of the UGC policy that lives behind the report button: reports have to be
// reviewable and actionable, or "robust, effective, and ongoing" moderation is a claim
// with nothing behind it.
adminRouter.get("/reports", adminAuthMiddleware, adminController.listReports);
adminRouter.patch(
    "/reports/:id",
    adminAuthMiddleware,
    requestValidator(actionReportValidator),
    adminController.actionReport,
);

export default adminRouter;
