import { CareKind } from '@vivamama/care-schedules';

import {
  API_MOTHER_LOGS,
  API_MOTHER_LOGS_DAILY,
  API_MOTHER_LOGS_SCHEDULE,
  API_MOTHER_MEDICINES,
} from '../constants/endpoints';
import { ApiEnvelope } from '../types/moodLog.types';
import {
  AppendLogType,
  DailyLogType,
  MedicineFrequency,
  MedicinePreset,
  MedicinesSnapshot,
  MotherLog,
} from '../types/motherLog.types';
import apiClientInterceptor from './apiClientInterceptor';

/**
 * Her logs, newest first. `from` / `to` are "YYYY-MM-DD"; omit `types` for every
 * readable type.
 */
export const getMotherLogs = async (params: {
  types?: (AppendLogType | DailyLogType)[];
  from?: string;
  to?: string;
  limit?: number;
}): Promise<MotherLog[]> => {
  const query: Record<string, string | number> = {};
  if (params.types?.length) query.types = params.types.join(',');
  if (params.from) query.from = params.from;
  if (params.to) query.to = params.to;
  if (params.limit) query.limit = params.limit;

  const res = await apiClientInterceptor().get<ApiEnvelope<MotherLog[]>>(API_MOTHER_LOGS, {
    params: query,
  });
  return res.data.data ?? [];
};

/** Append one entry for today. */
export const addMotherLog = async (
  logType: AppendLogType,
  fields: Record<string, any>,
): Promise<MotherLog> => {
  const res = await apiClientInterceptor().post<ApiEnvelope<MotherLog>>(API_MOTHER_LOGS, {
    logType,
    fields,
  });
  return res.data.data;
};

/** Remove one of today's entries. */
export const deleteMotherLog = async (id: string): Promise<void> => {
  await apiClientInterceptor().delete(`${API_MOTHER_LOGS}/${id}`);
};

/** Set today's running total for a tap counter (water glasses, baby kicks). */
export const setDailyMotherLog = async (
  logType: DailyLogType,
  fields: Record<string, number>,
): Promise<MotherLog> => {
  const res = await apiClientInterceptor().put<ApiEnvelope<MotherLog>>(API_MOTHER_LOGS_DAILY, {
    logType,
    fields,
  });
  return res.data.data;
};

/** BUG-029: what she marked on her schedule. A missed item is not done. */
export interface CareScheduleMarks {
  doneIds: string[];
  missedIds: string[];
}
export type CareScheduleStatus = 'done' | 'missed' | 'none';

type MarksEnvelope = ApiEnvelope<{ doneItemIds: string[]; missedItemIds?: string[] }>;
const toMarks = (data: MarksEnvelope['data'] | undefined): CareScheduleMarks => ({
  doneIds: data?.doneItemIds ?? [],
  missedIds: data?.missedItemIds ?? [],
});

export const getCareSchedule = async (kind: CareKind): Promise<CareScheduleMarks> => {
  const res = await apiClientInterceptor().get<MarksEnvelope>(API_MOTHER_LOGS_SCHEDULE[kind]);
  return toMarks(res.data.data);
};

export const setCareScheduleItem = async (
  kind: CareKind,
  itemId: string,
  status: CareScheduleStatus,
): Promise<CareScheduleMarks> => {
  const res = await apiClientInterceptor().put<MarksEnvelope>(
    `${API_MOTHER_LOGS_SCHEDULE[kind]}/${itemId}`,
    { status },
  );
  return toMarks(res.data.data);
};

export const getMedicines = async (): Promise<MedicinesSnapshot> => {
  const res = await apiClientInterceptor().get<ApiEnvelope<MedicinesSnapshot>>(API_MOTHER_MEDICINES);
  return res.data.data;
};

/** Add a preset or a medicine she named herself. */
export const addMedicine = async (
  medicine: { presetKey: MedicinePreset } | { name: string },
  frequency: MedicineFrequency,
): Promise<MedicinesSnapshot> => {
  const res = await apiClientInterceptor().post<ApiEnvelope<MedicinesSnapshot>>(
    API_MOTHER_MEDICINES,
    { ...medicine, frequency },
  );
  return res.data.data;
};

export const setMedicineTaken = async (id: string, taken: boolean): Promise<MedicinesSnapshot> => {
  const res = await apiClientInterceptor().put<ApiEnvelope<MedicinesSnapshot>>(
    `${API_MOTHER_MEDICINES}/${id}/taken`,
    { taken },
  );
  return res.data.data;
};
