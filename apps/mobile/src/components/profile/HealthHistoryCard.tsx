import Lucide from '@react-native-vector-icons/lucide';
import React from 'react';
import { useTranslation } from 'react-i18next';
import { Text, TouchableOpacity, View } from 'react-native';

import { colors } from '../../public/assets/colors';
import { globalStyles } from '../../public/styles/globalStyles';

interface HealthHistoryCardProps {
    status?: { complete: boolean; groups: string[]; missingGroups: string[] };
    onPress: () => void;
}

/**
 * BUG-023: "Your health history: 2 of 5 parts done" on My Profile, until it is complete.
 * The parts and what is missing come from the server (health-history.ts).
 */
export const HealthHistoryCard: React.FC<HealthHistoryCardProps> = ({ status, onPress }) => {
    const { t } = useTranslation();
    if (!status || status.complete || !status.groups.length) {
        return null;
    }
    const total = status.groups.length;
    const done = total - status.missingGroups.length;
    return (
        <TouchableOpacity
            onPress={onPress}
            activeOpacity={0.8}
            accessibilityRole="button"
            testID="health-history-card"
            style={{
                marginHorizontal: 20,
                marginTop: 16,
                padding: 16,
                borderRadius: 12,
                borderWidth: 1,
                borderColor: colors.purple,
                backgroundColor: colors.white,
                flexDirection: 'row',
                alignItems: 'center',
                gap: 12,
            }}
        >
            <Lucide name="clipboard-list" size={24} color={colors.darkPurple} />
            <View style={{ flex: 1 }}>
                <Text style={[globalStyles.fontBold, { fontSize: 15, color: colors.black }]}>
                    {t('profile.healthHistory.title')}
                </Text>
                <Text style={[globalStyles.fontSemiBold, { fontSize: 13, color: colors.darkPurple, marginTop: 2 }]}>
                    {t('profile.healthHistory.progress', { done, total })}
                </Text>
                <Text style={[globalStyles.fontRegular, { fontSize: 13, color: colors.darkGray, marginTop: 4 }]}>
                    {t('profile.healthHistory.body')}
                </Text>
            </View>
            <Lucide name="chevron-right" size={20} color={colors.darkPurple} />
        </TouchableOpacity>
    );
};
