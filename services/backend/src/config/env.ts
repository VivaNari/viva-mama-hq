const env = {
    NODE_ENV: process.env.NODE_ENV || "development",
    SERVICE_NAME: process.env.SERVICE_NAME || "my-service",
    SERVICE_VERSION: process.env.SERVICE_VERSION || "1.0.0",
    ENABLE_PII_REDACTION: process.env.ENABLE_PII_REDACTION === "true",
    MONGO_URI: process.env.MONGO_URI as string,
    MONGODB_HOST: process.env.MONGODB_HOST,
    MONGODB_PORT: process.env.MONGODB_PORT,
    MONGODB_USERNAME: process.env.MONGODB_USERNAME,
    MONGODB_PASSWORD: process.env.MONGODB_PASSWORD,
    MONGODB_DATABASE: process.env.MONGODB_DATABASE,
    PORT: Number(process.env.PORT),
    TWILIO_ACCOUNT_SID: process.env.TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN: process.env.TWILIO_AUTH_TOKEN,
    TWILIO_PHONE_NUMBER: process.env.TWILIO_PHONE_NUMBER,
    TWILIO_WHATSAPP_PHONE_NUMBER: process.env.TWILIO_WHATSAPP_PHONE_NUMBER,
    JWT_SECRET: process.env.JWT_SECRET,
    CRYPTO_PASSWORD: process.env.CRYPTO_PASSWORD,
    GOOGLE_CLIENT_ID: process.env.GOOGLE_CLIENT_ID,
    LOG_LEVEL: process.env.LOG_LEVEL || "info",
    LOG_PRETTY_PRINT: process.env.LOG_PRETTY_PRINT === "true",
    LOG_FILE_PATH: process.env.LOG_FILE_PATH || "./logs",
    LOG_TO_FILE: process.env.LOG_TO_FILE === "true",
    RAZORPAY_API_KEY: process.env.RAZORPAY_API_KEY,
    RAZORPAY_SECRET_KEY: process.env.RAZORPAY_SECRET_KEY,
    LLM_SERVER_URL: process.env.LLM_SERVER_URL as string,
    LLM_API_KEY: process.env.LLM_API_KEY as string,
    GETGABS_API_KEY: process.env.GETGABS_API_KEY as string,
    GETGABS_CAMPAIGN_ID: process.env.GETGABS_CAMPAIGN_ID as string,
    GETGABS_SENDER: process.env.GETGABS_SENDER as string,
    // Base URL of the ONIX BPP adapter's caller endpoint. Local docker: http://localhost:8082
    // (the onix-bpp container's published port). In prod set to the adapter's Cloud Run URL.
    BECKN_BPP_CALLER_URL: process.env.BECKN_BPP_CALLER_URL || "http://localhost:8082",
    // Cloud Scheduler -> cron job endpoints (see src/middlewares/cloudScheduler.middleware.ts).
    // Email of the service account Cloud Scheduler uses to mint the OIDC token. The middleware
    // only accepts tokens whose verified `email` claim matches this value.
    SCHEDULER_SA_EMAIL: process.env.SCHEDULER_SA_EMAIL,
    // Expected OIDC audience — this service's own Cloud Run base URL.
    CLOUD_RUN_URL: process.env.CLOUD_RUN_URL,
    // Shared-secret bypass for the cron endpoints, honoured ONLY in development so the jobs can
    // be curled locally without minting a real OIDC token. Never set this in prod/uat.
    CRON_DEV_SECRET: process.env.CRON_DEV_SECRET,
    // When true, run the legacy in-process node-cron scheduler (local dev only). In prod/uat the
    // jobs are driven by Cloud Scheduler hitting the HTTP endpoints, so this stays unset/false.
    ENABLE_IN_PROCESS_CRON: process.env.ENABLE_IN_PROCESS_CRON === "true",
    isDevelopment(): boolean {
        return env.NODE_ENV === "development";
    },

    isProduction(): boolean {
        return env.NODE_ENV === "production";
    },

    isTest(): boolean {
        return env.NODE_ENV === "test";
    },
};

export default env;
