/**
 * BUG-023 / BUG-024: the health history card on My Profile and the chat button.
 */
import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react-native';

import { HealthHistoryButton } from '../src/components/chatBubble/HealthHistoryButton';
import { HealthHistoryCard } from '../src/components/profile/HealthHistoryCard';
import {
    HISTORY_GROUPS,
    HISTORY_GROUP_OF_NODE,
    NODE_ID_TO_ONBOARDING_FIELD,
} from '../src/constants/onboardingFieldMap';

const mockNavigate = jest.fn();
jest.mock('@react-navigation/native', () => ({ useNavigation: () => ({ navigate: mockNavigate }) }));
jest.mock('react-i18next', () => ({
    useTranslation: () => ({
        t: (k: string, o?: Record<string, unknown>) => (o ? `${k} ${JSON.stringify(o)}` : k),
    }),
}));

describe('health history', () => {
    beforeEach(() => mockNavigate.mockClear());

    it('the chat button opens the profile at the first missing part', () => {
        render(<HealthHistoryButton suggestHistory />);
        fireEvent.press(screen.getByText('chat.addHealthDetails'));
        expect(mockNavigate).toHaveBeenCalledWith('EditProfile', { section: 'missing' });
    });

    it('no button on an ordinary answer', () => {
        render(<HealthHistoryButton />);
        expect(screen.queryByText('chat.addHealthDetails')).toBeNull();
    });

    it('the profile card shows progress until complete', () => {
        const onPress = jest.fn();
        const view = render(
            <HealthHistoryCard
                status={{
                    complete: false,
                    groups: ['medical', 'pregnancy', 'habits'],
                    missingGroups: ['pregnancy'],
                }}
                onPress={onPress}
            />,
        );
        expect(screen.getByText('profile.healthHistory.progress {"done":2,"total":3}')).toBeTruthy();
        fireEvent.press(screen.getByTestId('health-history-card'));
        expect(onPress).toHaveBeenCalled();

        view.rerender(
            <HealthHistoryCard
                status={{ complete: true, groups: ['medical'], missingGroups: [] }}
                onPress={onPress}
            />,
        );
        expect(screen.queryByTestId('health-history-card')).toBeNull();
    });

    it('every history question belongs to a group; sign-up questions to none', () => {
        for (const group of Object.values(HISTORY_GROUP_OF_NODE)) {
            expect(HISTORY_GROUPS).toContain(group);
        }
        for (const id of ['name', 'dob', 'location', 'delivery_date', 'delivery_outcome']) {
            expect(HISTORY_GROUP_OF_NODE[id]).toBeUndefined();
        }
        // Every editable history question is grouped.
        for (const id of Object.keys(NODE_ID_TO_ONBOARDING_FIELD)) {
            if (['name', 'dob', 'location', 'delivery_date', 'delivery_outcome'].includes(id)) continue;
            expect(HISTORY_GROUP_OF_NODE[id]).toBeDefined();
        }
    });
});
