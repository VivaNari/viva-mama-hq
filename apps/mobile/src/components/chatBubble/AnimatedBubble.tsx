import React, { useState, useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { ActivityIndicator, View, Text, TouchableOpacity, Image } from 'react-native';
import MaterialDesignIcons from '@react-native-vector-icons/material-design-icons';

import { colors } from '../../public/assets/colors';
import { globalStyles } from '../../public/styles/globalStyles';
import {
    IChatMessage,
    IOption,
} from '../../types/chat.types';
import { TYPING_SPEED_MS } from '../../constants/chat';
import {
    isAiMessage,
    isTextInputMessage,
    isMultiSelectMessage,
    isDeliveryDateNode,
    isStillBirthNode,
} from '../../utils/messageHelpers';
import { bubbleStyles } from './styles';
import { ConnectExpertButton } from './ConnectExpertButton';
import { CounsellorCallButton } from './CounsellorCallButton';
import { HealthHistoryButton } from './HealthHistoryButton';
import { SuggestedContentCards } from './SuggestedContentCards';
import { LogProposalCard } from './LogProposalCard';
import { MarkdownText } from './MarkdownText';
import { SpeakingWave } from './SpeakingWave';

interface AnimatedBubbleProps {
    message: IChatMessage;
    onAnimationComplete: () => void;
    onOptionSelect: (option: IOption) => void;
    onMultiOptionToggle: (option: IOption, allOptions: IOption[]) => void;
    selectedMultiOptions: Set<string>;
    onDatePickerOpen: () => void;
    onLmpDatePickerOpen: () => void;
    onNotPregnantSelect: () => void;
    onConsultExpert: () => void;
    onChatWithViva: () => void;
    onConnectExpert?: (expertId: string) => void;
    onSpeakPress?: (id: string, text: string) => void;
    isSpeaking?: boolean;
    isPreparingSpeech?: boolean;
}

export const AnimatedBubble: React.FC<AnimatedBubbleProps> = ({
    message,
    onAnimationComplete,
    onOptionSelect,
    onMultiOptionToggle,
    selectedMultiOptions,
    onDatePickerOpen,
    onLmpDatePickerOpen,
    // onNotPregnantSelect,
    onConsultExpert,
    onChatWithViva,
    onConnectExpert,
    onSpeakPress,
    isSpeaking,
    isPreparingSpeech,
}) => {
    const { t } = useTranslation();
    const [displayedText, setDisplayedText] = useState('');
    const [showOptions, setShowOptions] = useState(false);
    const intervalRef = useRef<NodeJS.Timeout | null>(null);

    const isAi = isAiMessage(message);
    const messageId = message.id;
    const isTextInput = isAi && isTextInputMessage(message);
    const isMultiSelect = isAi && isMultiSelectMessage(message);
    const isDeliveryDate = isAi && isDeliveryDateNode(message);
    const isStillBirth = isAi && isStillBirthNode(message);

    useEffect(() => {
        if (!isAi) {
            setDisplayedText(message.text);
            onAnimationComplete();
            return;
        }

        let charIndex = 0;
        const fullText = message.text;

        intervalRef.current = setInterval(() => {
            charIndex += 1;
            setDisplayedText(fullText.substring(0, charIndex));

            if (charIndex >= fullText.length) {
                if (intervalRef.current) {
                    clearInterval(intervalRef.current);
                }
                setShowOptions(true);
                onAnimationComplete();
            }
        }, TYPING_SPEED_MS);

        return () => {
            if (intervalRef.current) {
                clearInterval(intervalRef.current);
            }
        };
    }, [message, isAi, onAnimationComplete]);

    const renderDeliveryDateOptions = () => (
        <View style={bubbleStyles.optionsContainer}>
            <TouchableOpacity
                style={[bubbleStyles.optionButton, bubbleStyles.specialOptionButton]}
                onPress={onDatePickerOpen}
                accessibilityRole="button"
                accessibilityLabel="Select delivery date"
            >
                <Text style={[bubbleStyles.optionButtonText, bubbleStyles.specialOptionText, globalStyles.fontSemiBold]}>
                    {t('chat.selectDeliveryDate')}
                </Text>
            </TouchableOpacity>

            <TouchableOpacity
                style={bubbleStyles.optionButton}
                onPress={onLmpDatePickerOpen}
                accessibilityRole="button"
                accessibilityLabel="Enter last menstrual period date"
            >
                <Text style={[bubbleStyles.optionButtonText, globalStyles.fontSemiBold]}>
                    {t('chat.enterLmpDate')}
                </Text>
            </TouchableOpacity>

            {/* <TouchableOpacity
                style={bubbleStyles.optionButton}
                onPress={onNotPregnantSelect}
                accessibilityRole="button"
                accessibilityLabel="I'm not pregnant yet"
            >
                <Text style={[bubbleStyles.optionButtonText, globalStyles.fontSemiBold]}>
                    {t('chat.notPregnantYet')}
                </Text>
            </TouchableOpacity> */}
        </View>
    );

    const renderStillBirthOptions = () => (
        <View style={bubbleStyles.optionsContainer}>
            <TouchableOpacity
                style={[bubbleStyles.optionButton, bubbleStyles.specialOptionButton]}
                onPress={onConsultExpert}
                accessibilityRole="button"
                accessibilityLabel="Consult with an expert"
            >
                <Text style={[bubbleStyles.optionButtonText, bubbleStyles.specialOptionText, globalStyles.fontSemiBold]}>
                    {t('chat.consultExpert')}
                </Text>
            </TouchableOpacity>

            <TouchableOpacity
                style={bubbleStyles.optionButton}
                onPress={onChatWithViva}
                accessibilityRole="button"
                accessibilityLabel="Chat with Viva AI"
            >
                <Text style={[bubbleStyles.optionButtonText, globalStyles.fontSemiBold]}>
                    {t('chat.chatWithViva')}
                </Text>
            </TouchableOpacity>
        </View>
    );

    const renderOptions = () => {
        if (!isAi || message.options.length === 0) return null;

        return (
            <View style={bubbleStyles.optionsContainer}>
                {message.options.map((option) => {
                    const isSelected = selectedMultiOptions.has(option.id);

                    return (
                        <TouchableOpacity
                            key={option.id}
                            style={[
                                bubbleStyles.optionButton,
                                isMultiSelect && isSelected && bubbleStyles.optionButtonSelected,
                            ]}
                            onPress={() =>
                                isMultiSelect
                                    ? onMultiOptionToggle(option, message.options)
                                    : onOptionSelect(option)
                            }
                            accessibilityRole="button"
                            accessibilityLabel={option.label}
                            accessibilityState={{ selected: isSelected }}
                        >
                            <Text
                                style={[
                                    bubbleStyles.optionButtonText,
                                    globalStyles.fontSemiBold,
                                    isMultiSelect && isSelected && bubbleStyles.optionButtonTextSelected,
                                ]}
                            >
                                {option.label}
                            </Text>
                        </TouchableOpacity>
                    );
                })}
            </View>
        );
    };

    return (
        <View style={bubbleStyles.container}>
            {isAi ? <View
                style={{
                    alignItems: 'flex-start',
                    display: isAi ? "flex" : "none",
                    marginRight: 10
                }}
            >
                <Image
                    style={{ width: 30, height: 30, borderRadius: 20, marginBottom: 10, backgroundColor: "#E3E2F4" }}
                    source={isAi ? require("../../public/assets/images/avatar_mom.png") : require("../../public/assets/images/avatar_mom.png")}
                />
            </View> : <></>}
            <View style={{
                flexShrink: 1,
                maxWidth: '85%',
                alignSelf: isAi ? 'flex-start' : 'flex-end',
            }}>
                <View
                    style={[
                        bubbleStyles.bubble,
                        isAi ? bubbleStyles.aiBubble : bubbleStyles.userBubble,
                        { alignSelf: isAi ? 'flex-start' : 'flex-end' },
                    ]}
                    accessibilityRole="text"
                >
                    {isAi ? (
                        <MarkdownText
                            text={displayedText}
                            baseStyle={[
                                bubbleStyles.messageText,
                                globalStyles.fontSemiBold,
                                bubbleStyles.aiText,
                            ]}
                        />
                    ) : (
                        <Text
                            style={[
                                bubbleStyles.messageText,
                                globalStyles.fontSemiBold,
                                bubbleStyles.userText,
                            ]}
                        >
                            {displayedText}
                        </Text>
                    )}

                </View>
                {/* A reply to a spoken question starts talking while it is still typing,
                    which can last most of a minute. She must be able to stop it. */}
                {messageId && onSpeakPress && (isSpeaking || isPreparingSpeech) ? (
                    <TouchableOpacity
                        onPress={() => onSpeakPress(messageId, message.text ?? '')}
                        activeOpacity={0.2}
                        hitSlop={8}
                        style={{ paddingVertical: 8, alignSelf: 'flex-start', flexDirection: 'row', alignItems: 'center' }}
                        accessibilityRole="button"
                        accessibilityLabel={t('chat.voice.stopA11y')}
                        accessibilityState={{ busy: !!isPreparingSpeech }}
                    >
                        {isPreparingSpeech ? (
                            <ActivityIndicator size={20} color={colors.darkPurple} />
                        ) : (
                            <MaterialDesignIcons
                                name="stop-circle-outline"
                                size={20}
                                color={colors.darkPurple}
                            />
                        )}
                        {isSpeaking ? <SpeakingWave /> : null}
                    </TouchableOpacity>
                ) : null}
                {showOptions && isAi && (
                    <ConnectExpertButton
                        suggestedExperts={message.suggestedExperts}
                        onConnectExpert={onConnectExpert}
                    />
                )}

                {showOptions && isAi && (
                    <CounsellorCallButton suggestCounsellor={message.suggestCounsellor} />
                )}

                {showOptions && isAi && (
                    <HealthHistoryButton suggestHistory={message.suggestHistory} />
                )}

                {showOptions && isAi && (
                    <SuggestedContentCards suggestedContents={message.suggestedContents} />
                )}

                {showOptions && isAi && (
                    <LogProposalCard messageId={message.id} pendingLogs={message.pendingLogs} />
                )}

                {showOptions && isDeliveryDate && renderDeliveryDateOptions()}

                {showOptions && isStillBirth && renderStillBirthOptions()}

                {showOptions && !isTextInput && !isDeliveryDate && !isStillBirth && renderOptions()}
            </View>
        </View>
    );
};