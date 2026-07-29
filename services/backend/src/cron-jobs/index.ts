import cron from "node-cron";
// import { startOrContinueConversation } from "./startOrContinueConversation";
// import { calculateCurrentPostpartumWeek } from "./calculateCurrentPostpartumWeekForAllUsers";
import { currentWeekAndPreviousUpcomingDueDaysCalculator } from "./currentWeekAndPreviousUpcomingDueDaysCalculator";
import { logsReminders } from "./logsReminders";
import { dailyVivaInteraction } from "./dailyVivaInteraction";
import { weeklyContentNotification } from "./weeklyContentNotification";
import { subscriptionLifecycle } from "./subscriptionLifecycle";
import env from "../config/env";
import logger from "../utils/logger";

export const initScheduledJobs = () => {
    // In prod/uat these jobs are driven by Cloud Scheduler hitting the HTTP
    // endpoints at /api/v1/internal/jobs/* — in-process node-cron does not fire
    // reliably on Cloud Run (the instance scales to zero between requests, and
    // multiple instances would each run their own copy). Only enable the
    // in-process scheduler for local development.
    if (!env.ENABLE_IN_PROCESS_CRON) {
        logger.info("In-process cron disabled; jobs are driven by Cloud Scheduler");
        return;
    }

    logger.info("In-process cron enabled (development mode)");

    // cron.schedule("0 8 * * *", () => {
    //     startOrContinueConversation();
    // }); // run at everyday 8AM

    // cron.schedule("*/10 * * * * *", () => {
    //     startOrContinueConversation();
    // }); // run at every 2 minutes for development

    // cron.schedule("0 8 * * *", () => {
    //     console.log("Calculating postpartum weeks for all users...");
    //     calculateCurrentPostpartumWeek();
    // });

    // Advance each user's postpartum week, create the next weekly check-in
    // instance, update due days, and fire the "check-in due" notification.
    // Runs daily at 9:00 AM.
    cron.schedule("0 9 * * *", () => {
        currentWeekAndPreviousUpcomingDueDaysCalculator();
    });

    // 1. Logs Reminders (Every day at 10:00 AM)
    cron.schedule("19 10 * * *", () => {
        logsReminders();
    });

    // 2. Daily Viva Interaction (Every day at 9:00 AM)
    cron.schedule("0 9 * * *", () => {
        dailyVivaInteraction();
    });

    // 3. Weekly Content Notification (Every Sunday at 10:00 AM)
    cron.schedule("0 10 * * 0", () => {
        weeklyContentNotification();
    });

    // 4. Subscription lifecycle (Every day at 2:00 AM) — retire lapsed trials and
    // terms, expire unconsumed credits, send boundary reminders. Access control does
    // not depend on this running; see subscriptionLifecycle.ts.
    cron.schedule("11 12 * * *", () => {
        subscriptionLifecycle();
    });
};
