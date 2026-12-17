import React, { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { TouchableOpacity } from 'react-native';
import Clipboard from '@react-native-clipboard/clipboard';
import MaterialDesignIcons from '@react-native-vector-icons/material-design-icons';

import { colors } from '../../public/assets/colors';
import { toCopyText } from '../../utils/messageHelpers';

const COPIED_MS = 2000;

/** Copies a reply as plain text, and shows a tick for a moment. */
export const CopyAnswerButton: React.FC<{ text: string }> = ({ text }) => {
    const { t } = useTranslation();
    const [copied, setCopied] = useState(false);
    const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

    useEffect(() => () => {
        if (timer.current) clearTimeout(timer.current);
    }, []);

    const onPress = () => {
        Clipboard.setString(toCopyText(text));
        setCopied(true);
        if (timer.current) clearTimeout(timer.current);
        timer.current = setTimeout(() => setCopied(false), COPIED_MS);
    };

    return (
        <TouchableOpacity
            onPress={onPress}
            activeOpacity={0.2}
            hitSlop={6}
            accessibilityRole="button"
            accessibilityLabel={t(copied ? 'chat.copiedA11y' : 'chat.copyA11y')}
            accessibilityLiveRegion="polite"
        >
            <MaterialDesignIcons
                name={copied ? 'check' : 'content-copy'}
                size={20}
                color={colors.darkPurple}
            />
        </TouchableOpacity>
    );
};
