import React from 'react';
import { TouchableOpacity } from 'react-native';
import renderer, { act } from 'react-test-renderer';
import Clipboard from '@react-native-clipboard/clipboard';

import { CopyAnswerButton } from '../src/components/chatBubble/CopyAnswerButton';
import { toCopyText } from '../src/utils/messageHelpers';

jest.mock('react-i18next', () => ({ useTranslation: () => ({ t: (k: string) => k }) }));

describe('copying a reply', () => {
    it('drops the Markdown symbols and keeps every line', () => {
        expect(
            toCopyText('**See a doctor today**\n\n*   **Iron:** eat *dal* 🍲\n- BP 140/90\n1. Rest\n\n_Not a diagnosis._'),
        ).toBe('See a doctor today\n\n• Iron: eat dal 🍲\n• BP 140/90\n1. Rest\n\nNot a diagnosis.');
    });

    it('keeps link addresses and Hindi text', () => {
        expect(toCopyText('[Guide](https://a.in/x_y_z)\n**आज डॉक्टर को दिखाएँ**')).toBe(
            'Guide (https://a.in/x_y_z)\nआज डॉक्टर को दिखाएँ',
        );
    });

    it('copies on tap and shows a tick for two seconds', () => {
        jest.useFakeTimers();
        let tree!: renderer.ReactTestRenderer;
        act(() => { tree = renderer.create(<CopyAnswerButton text="**Rest** well" />); });
        const button = () => tree.root.findByType(TouchableOpacity);

        act(() => button().props.onPress());
        expect(Clipboard.setString).toHaveBeenCalledWith('Rest well');
        expect(button().props.accessibilityLabel).toBe('chat.copiedA11y');

        act(() => { jest.advanceTimersByTime(2000); });
        expect(button().props.accessibilityLabel).toBe('chat.copyA11y');
        act(() => tree.unmount());
        jest.useRealTimers();
    });
});
