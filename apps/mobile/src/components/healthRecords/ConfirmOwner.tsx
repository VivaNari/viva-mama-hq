import React from 'react';
import { Text, View } from 'react-native';
import { Lucide } from '@react-native-vector-icons/lucide';
import { useTranslation } from 'react-i18next';

import { colors } from '../../public/assets/colors';
import { globalStyles } from '../../public/styles';
import { logsStyles } from '../../public/styles/logsStyles';
import { PrimaryButton, SecondaryButton } from '../logs/Buttons';

interface IConfirmOwnerProps {
    onView: () => void;
    onAnswer: (mine: boolean) => void;
    /** Her answer is being sent. */
    busy?: boolean;
}

/**
 * BUG-035: the name on the record is not the one in the app. She checks the file and
 * says whether it is hers; Viva reads it only after a yes.
 */
const ConfirmOwner = ({ onView, onAnswer, busy = false }: IConfirmOwnerProps) => {
    const { t } = useTranslation();
    return (
        <View style={logsStyles.doneWrap} accessibilityLiveRegion="polite" testID="record-confirm-owner">
            <View style={[logsStyles.doneIcon, { backgroundColor: colors.vivaAmberBG }]}>
                <Lucide name="user-search" size={26} color={colors.vivaAmberText} />
            </View>
            <Text style={[logsStyles.doneTitle, globalStyles.fontBold]} accessibilityRole="header">
                {t('healthRecords.confirmTitle')}
            </Text>
            <Text style={[logsStyles.doneSub, globalStyles.fontRegular]}>{t('healthRecords.confirmBody')}</Text>
            <SecondaryButton label={t('healthRecords.viewFile')} onPress={onView} style={{ alignSelf: 'stretch' }} />
            <PrimaryButton
                label={t('healthRecords.confirmYes')}
                onPress={() => onAnswer(true)}
                disabled={busy}
                style={{ alignSelf: 'stretch' }}
            />
            <SecondaryButton
                label={t('healthRecords.confirmNo')}
                onPress={() => !busy && onAnswer(false)}
                style={{ alignSelf: 'stretch' }}
            />
        </View>
    );
};

export default ConfirmOwner;
