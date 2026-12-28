import Lucide from '@react-native-vector-icons/lucide';
import { useNavigation } from '@react-navigation/native';
import React from 'react';
import { useTranslation } from 'react-i18next';
import { Text, TouchableOpacity, View } from 'react-native';

import { colors } from '../../public/assets/colors';
import { globalStyles } from '../../public/styles/globalStyles';
import { bubbleStyles } from './styles';

interface HealthHistoryButtonProps {
    suggestHistory?: boolean;
}

/**
 * BUG-024: "Add your health details" under an answer that would be more personal with
 * her health history. Opens her profile at the first part still empty. Renders nothing
 * for most answers.
 */
export const HealthHistoryButton: React.FC<HealthHistoryButtonProps> = ({ suggestHistory }) => {
    if (!suggestHistory) {
        return null;
    }
    return <HistoryButton />;
};

const HistoryButton: React.FC = () => {
    const { t } = useTranslation();
    const navigation = useNavigation<any>();
    return (
        <View style={bubbleStyles.optionsContainer}>
            <TouchableOpacity
                style={[
                    bubbleStyles.optionButton,
                    bubbleStyles.specialOptionButton,
                    { flexDirection: 'row', justifyContent: 'center', gap: 6 },
                ]}
                onPress={() => navigation.navigate('EditProfile', { section: 'missing' })}
                accessibilityRole="button"
                accessibilityLabel={t('chat.addHealthDetails')}
            >
                <Lucide name="clipboard-list" size={16} color={colors.white} />
                <Text
                    style={[
                        bubbleStyles.optionButtonText,
                        bubbleStyles.specialOptionText,
                        globalStyles.fontSemiBold,
                    ]}
                >
                    {t('chat.addHealthDetails')}
                </Text>
            </TouchableOpacity>
        </View>
    );
};
