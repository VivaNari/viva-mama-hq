import { Router } from "express";
import cloudSchedulerMiddleware from "../../../../middlewares/cloudScheduler.middleware";
import {
    runLogsReminders,
    runDailyVivaInteraction,
    runWeeklyContentNotification,
    runWeekCalculator,
} from "../../controllers/cron-jobs/cron-jobs.controller";

/**
 * Internal cron-job endpoints driven by Google Cloud Scheduler.
 *
 * Mounted at /api/v1/internal/jobs. Every route is gated by
 * cloudSchedulerMiddleware (OIDC verification, with a dev-only secret bypass).
 */
const cronJobsRouter = Router();

cronJobsRouter.use(cloudSchedulerMiddleware);

cronJobsRouter.post("/logs-reminders", runLogsReminders);
cronJobsRouter.post("/daily-viva-interaction", runDailyVivaInteraction);
cronJobsRouter.post("/weekly-content-notification", runWeeklyContentNotification);
cronJobsRouter.post("/week-calculator", runWeekCalculator);

export default cronJobsRouter;
