import React from 'react';
import { Text, View } from 'react-native';
import { TFunction } from 'i18next';
import { useTranslation } from 'react-i18next';

import { JOURNEY_STAGES, JourneyStage } from '../../data/journey/journeyTypes';
import { globalStyles } from '../../public/styles';
import { journeyStyles as styles } from '../../public/styles/journeyStyles';
import { JourneyPosition } from '../../utils/journeyPosition';

type Placed = Extract<JourneyPosition, { kind: 'pregnant' | 'postpartum' }>;

const DAYS_PER_MONTH = 30.4375;

/** Weeks through pregnancy and the first six weeks; care milestones after that. */
const whereLabel = (position: Placed, t: TFunction): string => {
    if (position.kind === 'pregnant') {
        if (position.inLabour) return t('journey.where.labour');
        if (position.awaitingBirth) return t('journey.where.pastDue');
        return t('journey.where.week', { week: position.week });
    }
    if (position.day === 0) return t('journey.where.birthDay');
    if (position.stage === 'delivery') return t('journey.where.goingHome');
    if (position.day <= 42) return t('journey.where.weekAfterBirth', { week: Math.ceil(position.day / 7) });
    return t('journey.where.monthsAfterBirth', { months: Math.floor(position.day / DAYS_PER_MONTH) });
};

/** The stretches on the bar. Delivery is a marker between Pregnancy and Acute postpartum. */
const BAR_STAGES = JOURNEY_STAGES.filter(stage => stage !== 'delivery');
const MARKER_AFTER = BAR_STAGES.indexOf('pregnancy');
const ACUTE_POSTPARTUM_DAYS = 42;

const StageBar: React.FC<{ position: Placed }> = ({ position }) => {
    const { t } = useTranslation();
    // BUG-029: the birth is a moment. In labour she is at the marker; from the birth on
    // she is in Acute postpartum (days 0–2 still read "Birth day" / "Going home").
    const atMarker = position.stage === 'delivery' && position.kind === 'pregnant';
    const barStage: JourneyStage =
        position.stage === 'delivery'
            ? position.kind === 'pregnant'
                ? 'pregnancy'
                : 'acutePostpartum'
            : position.stage;
    const current = BAR_STAGES.indexOf(barStage);
    const progress =
        position.stage === 'delivery' && position.kind === 'postpartum'
            ? position.day / ACUTE_POSTPARTUM_DAYS
            : atMarker
              ? 1
              : position.progress;
    const born = position.kind === 'postpartum';

    const fill = (index: number): number => {
        if (index < current) return 1;
        return index === current ? progress : 0;
    };

    return (
        <View style={styles.bar}>
            <Text style={[styles.barCaption, globalStyles.fontBold]}>{t('journey.barCaption')}</Text>
            <View style={styles.barRow}>
                <Text style={[styles.barStage, globalStyles.fontBold]}>
                    {t(`journey.stages.${atMarker ? 'delivery' : barStage}`)}
                </Text>
                <Text style={[styles.barWhere, globalStyles.fontRegular]}>{whereLabel(position, t)}</Text>
            </View>
            <View style={styles.barSegments}>
                {BAR_STAGES.map((stage, index) => (
                    <React.Fragment key={stage}>
                        <View style={styles.barSegment} testID={`stage-segment-${stage}`}>
                            <View style={[styles.barFill, { width: `${Math.round(fill(index) * 100)}%` }]} />
                        </View>
                        {index === MARKER_AFTER ? (
                            <View
                                testID="stage-delivery-marker"
                                accessible
                                accessibilityLabel={t('journey.stages.delivery')}
                                accessibilityState={{ selected: atMarker }}
                                style={[
                                    styles.barMarker,
                                    born && styles.barMarkerPassed,
                                    atMarker && styles.barMarkerOn,
                                ]}
                            />
                        ) : null}
                    </React.Fragment>
                ))}
            </View>
            <View style={styles.barNames}>
                {BAR_STAGES.map((stage: JourneyStage, index) => (
                    <React.Fragment key={stage}>
                        <Text
                            style={[
                                styles.barName,
                                index === current && !atMarker
                                    ? [styles.barNameOn, globalStyles.fontSemiBold]
                                    : globalStyles.fontRegular,
                            ]}
                        >
                            {t(`journey.stages.${stage}`)}
                        </Text>
                        {index === MARKER_AFTER ? <View style={styles.barMarkerSpace} /> : null}
                    </React.Fragment>
                ))}
            </View>
        </View>
    );
};

export default StageBar;
