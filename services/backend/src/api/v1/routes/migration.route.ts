import { Router } from "express";
import authMiddleware from "../../../middlewares/authorization.middleware";
import { runAllMigrationsController } from "../controllers/migration/migration.controller";

const migrationRouter = Router();

/**
 * POST /api/v1/admin/migrate/run-all
 *
 * Runs all Hindi i18n migration steps in sequence.
 * Idempotent — safe to call multiple times.
 * Requires a valid user JWT (Authorization: Bearer <token>).
 */
migrationRouter.post(
    "/admin/migrate/run-all",
    authMiddleware(),
    runAllMigrationsController,
);

export default migrationRouter;

