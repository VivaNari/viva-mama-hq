import Lucide from '@react-native-vector-icons/lucide';
import { useNavigation } from '@react-navigation/native';
import React from 'react';
import { useTranslation } from 'react-i18next';
import { Image, StyleSheet, Text, TouchableOpacity, View } from 'react-native';

import { AnalyticsEvent, track } from '../../analytics';
import { useSubscriptionContext } from '../../context/SubscriptionContext';
import { colors } from '../../public/assets/colors';
import { globalStyles } from '../../public/styles/globalStyles';
import { ISuggestedContent } from '../../types/chat.types';
import YoutubeVideo, { extractYoutubeVideoId } from '../content/YoutubeVideo';

interface SuggestedContentCardsProps {
    suggestedContents?: ISuggestedContent[];
}

/**
 * Up to two articles or videos Viva suggested under her answer.
 *
 * The server has already checked each one against what she may see, and decided the
 * lock. A locked card shows a lock badge and opens the paywall, like a locked
 * ArticleCard; the article screen checks the lock again on its own, so a stale badge
 * can never open a premium article. Renders nothing when there are no cards, which is
 * the normal case.
 */
export const SuggestedContentCards: React.FC<SuggestedContentCardsProps> = ({
    suggestedContents,
}) => {
    const cards = (suggestedContents ?? []).slice(0, 2);
    // Every bubble renders this. Only touch navigation and the subscription context
    // when there is a card, so a bubble without cards needs neither provider.
    if (!cards.length) {
        return null;
    }
    return <CardList cards={cards} />;
};

const CardList: React.FC<{ cards: ISuggestedContent[] }> = ({ cards }) => {
    const { t } = useTranslation();
    const navigation = useNavigation() as any;
    const { openPaywall } = useSubscriptionContext();

    const open = (card: ISuggestedContent) => {
        if (card.locked) {
            openPaywall();
            return;
        }
        track(AnalyticsEvent.SELECT_CONTENT, {
            content_type: card.hasVideo ? 'video' : 'article',
            item_id: card.contentId,
        });
        navigation.navigate('ArticleDetails', { articleId: card.contentId });
    };

    return (
        <View style={styles.container}>
            <Text style={[styles.heading, globalStyles.fontSemiBold]}>
                {t('chat.suggestedReading')}
            </Text>
            {cards.map((card) => {
                // BUG-030: a video plays right here, in a frame joined to its card.
                const videoUrl =
                    !card.locked && card.videoUrl && extractYoutubeVideoId(card.videoUrl)
                        ? card.videoUrl
                        : null;
                return (
                    <View key={card.contentId}>
                        <TouchableOpacity
                            style={[styles.card, videoUrl ? styles.cardWithVideo : null]}
                            activeOpacity={0.8}
                            onPress={() => open(card)}
                            accessibilityRole="button"
                            accessibilityLabel={
                                card.locked
                                    ? t('chat.suggestedLockedA11y', { title: card.title })
                                    : card.title
                            }
                        >
                            <View style={styles.thumbWrap}>
                                {card.featuredImage ? (
                                    <Image source={{ uri: card.featuredImage }} style={styles.thumb} />
                                ) : (
                                    <View style={[styles.thumb, styles.thumbEmpty]} />
                                )}
                                {card.hasVideo && (
                                    <View style={styles.play}>
                                        <Lucide name="play" size={12} color={colors.darkPurple} />
                                    </View>
                                )}
                            </View>
                            <Text
                                style={[styles.title, globalStyles.fontSemiBold]}
                                numberOfLines={3}
                            >
                                {card.title}
                            </Text>
                            {card.locked ? (
                                <View style={styles.lockBadge}>
                                    <Lucide name="lock" size={12} color={colors.white} />
                                    <Text style={[styles.lockText, globalStyles.fontSemiBold]}>
                                        {t('chat.premium')}
                                    </Text>
                                </View>
                            ) : (
                                <Lucide name="chevron-right" size={18} color={colors.darkPurple} />
                            )}
                        </TouchableOpacity>
                        {videoUrl && <YoutubeVideo url={videoUrl} style={styles.videoFrame} />}
                    </View>
                );
            })}
        </View>
    );
};

const styles = StyleSheet.create({
    container: {
        marginTop: 12,
        gap: 8,
    },
    heading: {
        fontSize: 13,
        color: colors.darkGray,
    },
    card: {
        flexDirection: 'row',
        alignItems: 'center',
        gap: 10,
        padding: 8,
        borderRadius: 12,
        borderWidth: 1,
        borderColor: colors.purple,
        backgroundColor: colors.white,
    },
    // Joined to the video frame below it: one outline around both.
    cardWithVideo: {
        borderBottomLeftRadius: 0,
        borderBottomRightRadius: 0,
        borderBottomWidth: 0,
    },
    videoFrame: {
        borderWidth: 1,
        borderTopWidth: 0,
        borderColor: colors.purple,
        borderBottomLeftRadius: 12,
        borderBottomRightRadius: 12,
        backgroundColor: colors.black,
    },
    thumbWrap: {
        position: 'relative',
    },
    thumb: {
        width: 56,
        height: 56,
        borderRadius: 8,
        resizeMode: 'cover',
    },
    thumbEmpty: {
        backgroundColor: colors.lightGray,
    },
    play: {
        position: 'absolute',
        top: 18,
        left: 18,
        padding: 4,
        borderRadius: 12,
        backgroundColor: colors.white,
    },
    title: {
        flex: 1,
        fontSize: 14,
        color: colors.black,
    },
    lockBadge: {
        flexDirection: 'row',
        alignItems: 'center',
        gap: 4,
        paddingHorizontal: 8,
        paddingVertical: 4,
        borderRadius: 12,
        backgroundColor: colors.darkPurple,
    },
    lockText: {
        fontSize: 11,
        color: colors.white,
    },
});
