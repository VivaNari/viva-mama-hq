import { VACCINATION_SCHEDULE_WINDOWS } from "@vivamama/infant-schedules";
import { Types } from "mongoose";

import { VACCINE_KEYS_BY_SECTOR } from "../../constants/vaccine-keys";
import growthLogModel from "../../models/growth-log.model";
import UserModel from "../../models/user.model";
import vaccinationLogModel from "../../models/vaccination-log.model";
import { EVaccinationSector, IChild } from "../../types/user.types";

/**
 * Baby logs from chat (BUG-016): which child she means, and which vaccine doses a
 * "6-week shots" or "BCG" message stands for. The writes themselves go through the
 * baby log screens' own services, so a chat entry is the same as a tapped one.
 */

type TSector = "public" | "private";

const sectorOf = (child: IChild): TSector =>
    child.vaccination_sector === EVaccinationSector.PRIVATE ? "private" : "public";

/** Each family's dose keys start with one of these. `ipv_` does not match `fipv_ipv_`. */
const FAMILY_PREFIXES: Record<string, string[]> = {
    bcg: ["bcg"],
    opv: ["opv_"],
    hepatitis_b: ["hepatitis_b_"],
    hepatitis_a: ["hepatitis_a_"],
    pentavalent: ["pentavalent_"],
    rotavirus: ["rotavirus_rvv_"],
    pcv: ["pcv_"],
    ipv: ["fipv_ipv_", "ipv_"],
    mmr: ["mmr_"],
    mr: ["measles_rubella_mr_"],
    je: ["je_"],
    vitamin_a: ["vitamin_a_"],
    dpt: ["dpt_booster_", "dtwp_dtap_"],
    hib: ["hib_"],
    influenza: ["influenza_"],
    varicella: ["varicella_"],
};

/** Her children, for matching the chatbot's name hint. */
export const loadChildren = async (userId: string): Promise<IChild[]> => {
    const user = await UserModel.findOne({ _id: userId }, { childs: 1 }).lean();
    return ((user?.childs ?? []) as IChild[]).filter((c) => c && c._id);
};

/**
 * The child a baby log is for: the one she named, or her only child. Null when that is
 * unclear; the chatbot asks "which baby?" before proposing, so this is a backstop.
 */
export const resolveChild = (children: IChild[], childName?: string): IChild | null => {
    const name = childName?.trim().toLowerCase();
    if (name) {
        const matches = children.filter((c) => (c.name ?? "").trim().toLowerCase() === name);
        return matches.length === 1 ? (matches[0] ?? null) : null;
    }
    return children.length === 1 ? (children[0] ?? null) : null;
};

/** Doses at the visit she named ("6 weeks", "birth", "9 months"), on her child's schedule. */
const visitKeys = (sector: TSector, visit?: { unit: string; n?: number }): string[] => {
    if (!visit) return [];
    const windows = VACCINATION_SCHEDULE_WINDOWS[sector] as ReadonlyArray<{
        key: string;
        due: { unit: string; from: number; to: number };
        doseKeys: readonly string[];
    }>;
    const match = windows.find((w) => {
        if (visit.unit === "birth") return w.key === "birth";
        return w.key !== "birth" && w.due.unit === visit.unit && w.due.from <= (visit.n ?? -1) && (visit.n ?? -1) <= w.due.to;
    });
    return match ? [...match.doseKeys] : [];
};

/** One named vaccine: the dose she said, or the first one not yet recorded. */
const familyKey = (
    sector: TSector,
    family: string,
    dose: number | undefined,
    recorded: Set<string>,
): string | null => {
    const prefixes = FAMILY_PREFIXES[family] ?? [];
    const keys = (VACCINE_KEYS_BY_SECTOR[sector] as readonly string[]).filter((k) =>
        prefixes.some((p) => k === p || k.startsWith(p)),
    );
    if (keys.length === 0) return null;
    if (dose !== undefined) return keys.find((k) => k.endsWith(`_${dose}`)) ?? null;
    return keys.find((k) => !recorded.has(k)) ?? null;
};

/**
 * The dose keys a vaccine proposal stands for, on this child's schedule, minus doses
 * already recorded. Empty means there is nothing new to save.
 */
export const vaccineKeysFor = async (
    userId: string,
    child: IChild,
    fields: { visit?: { unit: string; n?: number }; vaccines?: Array<{ family: string; dose?: number }> },
): Promise<string[]> => {
    const sector = sectorOf(child);
    const logs = await vaccinationLogModel
        .find({ userId, childId: child._id }, { vaccineKey: 1 })
        .lean();
    const recorded = new Set(logs.map((l) => String(l.vaccineKey)));

    const keys = new Set(visitKeys(sector, fields.visit));
    for (const v of fields.vaccines ?? []) {
        const key = familyKey(sector, v.family, v.dose, recorded);
        if (key) keys.add(key);
    }
    const allowed = VACCINE_KEYS_BY_SECTOR[sector] as readonly string[];
    return [...keys].filter((k) => allowed.includes(k) && !recorded.has(k));
};

/**
 * Today's growth entry with her new values on top. The upsert replaces all three
 * measurements, so a chat "weight 4.2" must not wipe a length logged earlier today.
 */
export const mergedGrowth = async (
    userId: string,
    childId: string,
    measuredOn: Date,
    fields: { weight_kg?: number; length_cm?: number; head_circumference_cm?: number },
) => {
    const existing = await growthLogModel
        .findOne({ userId, childId: new Types.ObjectId(childId), measuredOn })
        .lean();
    const before = (existing?.measurements ?? {}) as Record<string, number | null>;
    return {
        weight_kg: fields.weight_kg ?? before.weight_kg ?? null,
        length_cm: fields.length_cm ?? before.length_cm ?? null,
        head_circumference_cm: fields.head_circumference_cm ?? before.head_circumference_cm ?? null,
    };
};
