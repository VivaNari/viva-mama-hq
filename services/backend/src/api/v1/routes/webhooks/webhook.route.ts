import { Router } from "express";
import { handleRazorpayWebhook } from "../../controllers/webhooks/razorpay-webhook.controller";

const webhookRouter = Router();

/**
 * No authMiddleware: the HMAC signature over the raw body is the authentication.
 * Mounted under /api/v1/webhooks/ so the raw-body hook in app.ts applies.
 */
webhookRouter.post("/webhooks/razorpay", handleRazorpayWebhook);

export default webhookRouter;
