import { CHAT_SESSION_URL } from '../src/constants/endpoints';

// BUG-003: onboarding opens after the intro slides, so it asks the server to skip the
// intro message. Other guided flows (check-in, baby onboarding) keep their first node.
describe('CHAT_SESSION_URL', () => {
    it('asks to skip the intro message for onboarding only', () => {
        expect(CHAT_SESSION_URL('onboarding-flow-v3', 't', 'ONBOARDING')).toContain('&skipIntro=1');
        expect(CHAT_SESSION_URL('weekly-checkin-v1', 't', 'CHECK_IN')).not.toContain('skipIntro');
        expect(CHAT_SESSION_URL('baby-onboarding-v1', 't', 'CHILD_ONBOARDING')).not.toContain('skipIntro');
    });
});
