/**
 * BUG-030: a suggested video plays in the chat, in a frame joined to its card.
 */
import React from 'react';
import { render, screen } from '@testing-library/react-native';

import { SuggestedContentCards } from '../src/components/chatBubble/SuggestedContentCards';
import { extractYoutubeVideoId } from '../src/components/content/YoutubeVideo';

jest.mock('@react-navigation/native', () => ({ useNavigation: () => ({ navigate: jest.fn() }) }));
jest.mock('../src/context/SubscriptionContext', () => ({
    useSubscriptionContext: () => ({ openPaywall: jest.fn() }),
}));
jest.mock('../src/analytics', () => ({
    AnalyticsEvent: { SELECT_CONTENT: 'select_content', VIDEO_STARTED: 'v1', VIDEO_COMPLETED: 'v2' },
    track: jest.fn(),
}));
jest.mock('react-i18next', () => ({ useTranslation: () => ({ t: (k: string) => k }) }));

const card = (over: Record<string, unknown>) => ({
    contentId: String(Math.random()),
    title: 'Bathing your baby',
    locked: false,
    hasVideo: true,
    ...over,
});

describe('suggested video in the chat', () => {
    it('reads YouTube ids', () => {
        expect(extractYoutubeVideoId('https://youtu.be/abcdefghijk')).toBe('abcdefghijk');
        expect(extractYoutubeVideoId('https://www.youtube.com/watch?v=abcdefghijk')).toBe('abcdefghijk');
        expect(extractYoutubeVideoId('https://example.com/video.mp4')).toBeNull();
    });

    it('shows a player frame under an unlocked video card', () => {
        render(
            <SuggestedContentCards
                suggestedContents={[card({ videoUrl: 'https://youtu.be/abcdefghijk' })]}
            />,
        );
        expect(screen.getByTestId('youtube-video')).toBeTruthy();
    });

    it('no player for a locked card, an article, or a non-YouTube link', () => {
        render(
            <SuggestedContentCards
                suggestedContents={[
                    card({ locked: true, videoUrl: 'https://youtu.be/abcdefghijk' }),
                    card({ hasVideo: false }),
                ]}
            />,
        );
        expect(screen.queryByTestId('youtube-video')).toBeNull();
        render(
            <SuggestedContentCards
                suggestedContents={[card({ videoUrl: 'https://example.com/v.mp4' })]}
            />,
        );
        expect(screen.queryByTestId('youtube-video')).toBeNull();
    });
});
