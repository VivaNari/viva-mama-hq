import Lucide from '@react-native-vector-icons/lucide';
import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Text, TouchableOpacity, View } from 'react-native';

import { useCareManagerBooking } from '../../hooks/useCareManagerBooking';
import { colors } from '../../public/assets/colors';
import { globalStyles } from '../../public/styles/globalStyles';
import BookingConfirmedModal from '../consultation/BookingConfirmedModal';
import ConsultationBookingSheet from '../consultation/ConsultationBookingSheet';
import { bubbleStyles } from './styles';

interface CounsellorCallButtonProps {
    suggestCounsellor?: boolean;
}

/**
 * "Request a call with a VivaMama counsellor" under an answer that offered one
 * (client review row 9: open the booking from the answer, not only describe it).
 *
 * Opens the same booking sheet as the Experts chip above the chat, so credit, fee and
 * payment work exactly as there. Renders nothing for most answers.
 */
export const CounsellorCallButton: React.FC<CounsellorCallButtonProps> = ({
    suggestCounsellor,
}) => {
    // Every bubble renders this; only a bubble with the button touches the auth and
    // subscription contexts the booking hook needs.
    if (!suggestCounsellor) {
        return null;
    }
    return <CounsellorCall />;
};

const CounsellorCall: React.FC = () => {
    const { t } = useTranslation();
    const [showBooking, setShowBooking] = useState(false);
    const [showBooked, setShowBooked] = useState(false);
    const { credits, hasCredit, fee, loading, book } = useCareManagerBooking(() =>
        setShowBooked(true),
    );

    return (
        <View style={bubbleStyles.optionsContainer}>
            <TouchableOpacity
                style={[
                    bubbleStyles.optionButton,
                    bubbleStyles.specialOptionButton,
                    { flexDirection: 'row', justifyContent: 'center', gap: 6 },
                ]}
                onPress={() => setShowBooking(true)}
                accessibilityRole="button"
                accessibilityLabel={t('chat.requestCounsellorCall')}
            >
                <Lucide name="message-circle-heart" size={16} color={colors.white} />
                <Text
                    style={[
                        bubbleStyles.optionButtonText,
                        bubbleStyles.specialOptionText,
                        globalStyles.fontSemiBold,
                    ]}
                >
                    {t('chat.requestCounsellorCall')}
                </Text>
            </TouchableOpacity>

            <ConsultationBookingSheet
                visible={showBooking}
                onClose={() => setShowBooking(false)}
                onConfirm={async (date, slot) => {
                    setShowBooking(false);
                    await book(date, slot);
                }}
                title={t('careManager.requestCallTitle')}
                credits={credits}
                feeAmount={fee}
                confirmLabel={
                    hasCredit
                        ? t('careManager.requestWithCredit', { count: credits })
                        : fee
                            ? t('careManager.requestWithFee', { amount: fee })
                            : t('careManager.requestCallback')
                }
                submitting={loading}
            />
            <BookingConfirmedModal visible={showBooked} onDismiss={() => setShowBooked(false)} />
        </View>
    );
};
