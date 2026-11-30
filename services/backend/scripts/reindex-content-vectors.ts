/**
 * Re-embeds every approved content search profile in the chatbot and removes vectors of
 * profiles that are no longer approved. Safe to run any time; unchanged ones are skipped.
 *
 *   npx ts-node scripts/reindex-content-vectors.ts
 *
 * Needs LLM_SERVER_URL and LLM_API_KEY (the chatbot reads Mongo itself).
 */
// First: config/env reads process.env as it is imported.
import "dotenv/config";
import LLMService from "../src/services/llm/llm.service";

async function main() {
    const result = await new LLMService().reindexContentVectors();
    console.log(
        `embedded=${result.embedded} removed=${result.removed} approved=${result.approved}`,
    );
}

main().catch((err) => {
    console.error(`Reindex failed: ${(err as Error).message}`);
    process.exitCode = 1;
});
