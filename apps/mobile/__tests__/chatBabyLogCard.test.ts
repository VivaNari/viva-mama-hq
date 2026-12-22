import { describePendingLog } from '../src/components/chatBubble/LogProposalCard';
import { IPendingLog } from '../src/types/chat.types';

// Returns the key with its options, so the assertions read what was asked for.
const t = ((key: string, options?: Record<string, unknown>) =>
    options ? `${key}${JSON.stringify(options)}` : key) as never;

const item = (logType: string, fields: Record<string, unknown>): IPendingLog => ({
    _id: '1',
    logType,
    fields: { childName: 'Riya', ...fields },
    status: 'pending',
    childId: 'c1',
});

describe('baby logs on the chat card (BUG-016)', () => {
    it('names the child and the diaper', () => {
        expect(describePendingLog(item('diaper', { kind: 'dirty', count: 2 }), t)).toBe(
            'Riya · chatLogs.baby.diaper{"kind":"infant.diaper.dirty","count":2}',
        );
    });

    it('shows a bottle feed and a breastfeed', () => {
        expect(describePendingLog(item('baby_feed', { milkSource: 'formula', deliveryMethod: 'bottle', ml: 60 }), t)).toBe(
            'Riya · chatLogs.baby.milk{"milk":"infant.feeding.milkFormula","ml":60}',
        );
        expect(
            describePendingLog(item('baby_feed', { milkSource: 'breastmilk', deliveryMethod: 'direct', side: 'left', minutes: 15 }), t),
        ).toBe('Riya · chatLogs.baby.breastfeed{"minutes":15,"side":"infant.feeding.sideLeft"}');
    });

    it('names each vaccine dose as the vaccination screen does', () => {
        expect(describePendingLog(item('vaccine', { vaccineKeys: ['bcg', 'pentavalent_1', 'opv_1'] }), t)).toBe(
            'Riya · chatLogs.baby.vaccines{"names":"BCG, Pentavalent 1, OPV 1"}',
        );
    });

    it('lists only the growth values she gave', () => {
        expect(describePendingLog(item('baby_growth', { weight_kg: 4.2 }), t)).toBe(
            'Riya · infant.growth.weightLabel 4.2 infant.growth.unitKg',
        );
    });
});
