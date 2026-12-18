import { isConnectGreeting, latestChatbotIds } from '../src/utils/messageHelpers';

/**
 * BUG-001: after a reconnect the greeting (no session, not saved) was the newest AI
 * message, so the next question started a new chatbot session and lost the mood check.
 */
const ai = (id: string, sessionId = '', conversationId = '') =>
    ({ type: 'ai', id, flowInstanceId: 'chatbot', text: 'x', options: [], timestamp: 0, uuid: '', sessionId, conversationId }) as any;
const user = (id: string) => ({ type: 'user', id, text: '3', timestamp: 0 }) as any;
const SAVED = 'a'.repeat(24);

describe('latestChatbotIds', () => {
    it('keeps the session after a repeated greeting', () => {
        const messages = [ai('g1'), user('u1'), ai(SAVED, 'sess-1', 'conv-1'), ai('g2')];
        expect(latestChatbotIds(messages)).toEqual({ sessionId: 'sess-1', conversationId: 'conv-1' });
    });

    it('uses the newest session when there are several', () => {
        const messages = [ai(SAVED, 'old', 'c-old'), ai('b'.repeat(24), 'new', 'c-new')];
        expect(latestChatbotIds(messages)).toEqual({ sessionId: 'new', conversationId: 'c-new' });
    });

    it('has none before her first answer', () => {
        expect(latestChatbotIds([ai('g1')])).toEqual({ sessionId: undefined, conversationId: undefined });
    });
});

describe('isConnectGreeting', () => {
    it('is the unsaved greeting with no session', () => {
        expect(isConnectGreeting({ id: 'f47ac10b-58cc-4372-a567-0e02b2c3d479' })).toBe(true);
    });

    it('is never a real reply', () => {
        expect(isConnectGreeting({ id: SAVED, sessionId: 'sess-1' })).toBe(false);
        expect(isConnectGreeting({ id: SAVED })).toBe(false);
    });
});
