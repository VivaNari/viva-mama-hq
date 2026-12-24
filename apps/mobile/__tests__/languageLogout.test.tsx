/**
 * BUG-031: logging out clears the language choice, so the next sign-in starts at
 * the language screen. A language picked before the first sign-in is kept.
 */
import React from 'react';
import { Text } from 'react-native';
import { act, render, screen, waitFor } from '@testing-library/react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';

import { LanguageProvider, useLanguage } from '../src/context/LanguageContext';
import { LANGUAGE_STORAGE_KEY } from '../src/i18n/languages';

let mockToken: string | null = null;

jest.mock('../src/context/AuthContext', () => ({
    useAuth: () => ({ userToken: mockToken }),
}));
jest.mock('../src/api/updateuserData', () => ({
    updatePreferredLanguage: jest.fn(() => Promise.resolve()),
}));
jest.mock('../src/api/userData.api', () => ({
    getUserData: jest.fn(() => Promise.resolve({ data: {} })),
}));
jest.mock('../src/analytics', () => ({
    AnalyticsEvent: { LANGUAGE_SELECTED: 'language_selected' },
    UserProperty: { APP_LANGUAGE: 'app_language' },
    track: jest.fn(),
    recordError: jest.fn(),
    setUserProps: jest.fn(),
}));

const Probe = () => {
    const { hasSelectedLanguage, isLanguageReady } = useLanguage();
    return <Text>{isLanguageReady ? (hasSelectedLanguage ? 'chosen' : 'not-chosen') : 'loading'}</Text>;
};

const tree = () => (
    <LanguageProvider>
        <Probe />
    </LanguageProvider>
);

describe('language choice on logout (BUG-031)', () => {
    beforeEach(async () => {
        await AsyncStorage.clear();
    });

    it('is forgotten when she logs out', async () => {
        await AsyncStorage.setItem(LANGUAGE_STORAGE_KEY, 'hi');
        mockToken = 'token';
        const view = render(tree());
        await waitFor(() => expect(screen.getByText('chosen')).toBeTruthy(), { timeout: 8000 });

        mockToken = null;
        await act(async () => view.rerender(tree()));
        expect(screen.getByText('not-chosen')).toBeTruthy();
    });

    it('is kept on a first launch with no sign-in yet', async () => {
        await AsyncStorage.setItem(LANGUAGE_STORAGE_KEY, 'hi');
        mockToken = null;
        const view = render(tree());
        await waitFor(() => expect(screen.getByText('chosen')).toBeTruthy(), { timeout: 8000 });
        await act(async () => view.rerender(tree()));
        expect(screen.getByText('chosen')).toBeTruthy();
    });
});
