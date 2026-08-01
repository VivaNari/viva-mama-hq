import { messages } from "../../constants/messages";

/**
 * Raised when the coordinator's confirmed time lands outside the window the patient
 * picked and the caller has not yet said that is deliberate.
 *
 * This is not a rejection — the coordinator may confirm any time, because the real slot
 * is settled with the consultant over WhatsApp and often moves. It exists so the panel
 * gets exactly one chance to surface the mismatch *before* anything is written, since a
 * time typed as 10:30 without an offset lands at 4:00 PM IST and the patient would be
 * the one to discover it. Re-sending with the acknowledgement goes straight through.
 */
export class OutsideSlotConfirmationRequiredError extends Error {
    constructor(public readonly preferredSlotLabel: string | null) {
        super(
            preferredSlotLabel
                ? `${messages.CONFIRMED_TIME_OUTSIDE_SLOT} (${preferredSlotLabel})`
                : messages.CONFIRMED_TIME_OUTSIDE_SLOT,
        );
        this.name = "OutsideSlotConfirmationRequiredError";
    }
}
