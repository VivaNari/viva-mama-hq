/**
 * Pregnancy date bounds. A last period entered as today, or a due date ~40 weeks out,
 * used to be stored as gestational week 0, and Viva told the mother she was
 * "0 weeks pregnant" (client review, row 4).
 */
import { getPregnancyDateBounds, isOutsideBounds } from "../src/utils/messageHelpers";

const DAY = 24 * 60 * 60 * 1000;
const fromToday = (days: number) => {
    const d = new Date();
    d.setHours(12, 0, 0, 0);
    return new Date(d.getTime() + days * DAY);
};

describe("pregnancy date bounds", () => {
    const { lmp, dueDate } = getPregnancyDateBounds();

    it("rejects a last period today, in the future, or more than 40 weeks ago", () => {
        expect(isOutsideBounds(fromToday(0), lmp)).toBe(true);
        expect(isOutsideBounds(fromToday(5), lmp)).toBe(true);
        expect(isOutsideBounds(fromToday(-13), lmp)).toBe(true);
        expect(isOutsideBounds(fromToday(-281), lmp)).toBe(true);
    });

    it("accepts a last period between 2 and 40 weeks ago", () => {
        expect(isOutsideBounds(fromToday(-14), lmp)).toBe(false);
        expect(isOutsideBounds(fromToday(-70), lmp)).toBe(false);
        expect(isOutsideBounds(fromToday(-280), lmp)).toBe(false);
    });

    it("caps the due date at 38 weeks ahead but leaves past delivery dates open", () => {
        expect(isOutsideBounds(fromToday(267), dueDate)).toBe(true);
        expect(isOutsideBounds(fromToday(266), dueDate)).toBe(false);
        expect(isOutsideBounds(fromToday(100), dueDate)).toBe(false);
        expect(isOutsideBounds(fromToday(-30), dueDate)).toBe(false);
    });
});
