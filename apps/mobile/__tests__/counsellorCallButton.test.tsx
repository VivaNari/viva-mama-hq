/**
 * "Request a call with a VivaMama counsellor" under a chat answer (client review row 9).
 *
 * Run:  npx jest counsellorCallButton
 */
import React from 'react';
import { fireEvent, render } from '@testing-library/react-native';
import { I18nextProvider } from 'react-i18next';

import { CounsellorCallButton } from '../src/components/chatBubble/CounsellorCallButton';
import i18n from '../src/i18n';

const mockBooking = jest.fn();
jest.mock('../src/hooks/useCareManagerBooking', () => ({
  useCareManagerBooking: () => {
    mockBooking();
    return { credits: 0, hasCredit: false, fee: 99, loading: false, book: jest.fn() };
  },
}));
jest.mock('../src/components/consultation/ConsultationBookingSheet', () => {
  const { Text } = require('react-native');
  return {
    __esModule: true,
    default: ({ visible, confirmLabel }: any) => (visible ? <Text>{`sheet: ${confirmLabel}`}</Text> : null),
  };
});
jest.mock('../src/components/consultation/BookingConfirmedModal', () => ({ __esModule: true, default: () => null }));

const show = (flag?: boolean) =>
  render(
    <I18nextProvider i18n={i18n}>
      <CounsellorCallButton suggestCounsellor={flag} />
    </I18nextProvider>,
  );

beforeEach(async () => {
  jest.clearAllMocks();
  await i18n.changeLanguage('en');
});

it('renders nothing, and needs no booking context, for an ordinary answer', () => {
  const screen = show(undefined);
  expect(screen.toJSON()).toBeNull();
  expect(mockBooking).not.toHaveBeenCalled();
});

it('opens the counsellor booking sheet with the live fee', () => {
  const screen = show(true);
  fireEvent.press(screen.getByText('Request a call with a VivaMama counsellor'));
  expect(screen.getByText(/^sheet: /)).toBeTruthy();
  expect(screen.getByText(/99/)).toBeTruthy();
});

it('has a Hindi label', async () => {
  await i18n.changeLanguage('hi');
  const screen = show(true);
  expect(screen.getByText('VivaMama काउंसलर से कॉल रिक्वेस्ट करें')).toBeTruthy();
});
