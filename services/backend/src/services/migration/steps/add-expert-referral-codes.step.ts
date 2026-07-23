import expertModel from "../../../models/expert.model";
import { EExpertCategory } from "../../../types/expert.types";

export async function migrate(): Promise<{ updated: number; missing: number }> {
    console.log("Starting migration to add referral codes and categories to experts...");

    // Fetch all experts that might be missing a referralCode or have it set to null
    const experts = await expertModel.find({
        $or: [{ referralCode: { $exists: false } }, { referralCode: null }],
    });

    if (experts.length === 0) {
        console.log("No experts found that need updating.");
        return { updated: 0, missing: 0 };
    }

    const initialsCount: Record<string, number> = {};
    let updatedCount = 0;

    for (const expert of experts) {
        // 1. Generate Referral Code
        const nameParts = expert.name
            .trim()
            .split(/\s+/)
            .filter((part: string) => {
                const lower = part.toLowerCase();
                return lower !== "dr" && lower !== "dr.";
            });
        let initials = "";

        if (nameParts.length >= 2) {
            // First char of first name, First char of second name
            initials = `${nameParts[0]!.charAt(0)}${nameParts[1]!.charAt(0)}`.toUpperCase();
        } else if (nameParts.length === 1) {
            // If only one name, take first two characters or just the first
            initials = nameParts[0]!.substring(0, 2).toUpperCase();
        } else {
            // Fallback for weird edge cases
            initials = "EX";
        }

        if (!initialsCount[initials]) {
            initialsCount[initials] = 1;
        } else {
            initialsCount[initials] = (initialsCount[initials] || 0) + 1;
        }

        const counter = initialsCount[initials];
        const referralCode = `${initials}${counter}2026`;

        // 2. Assign Category based on speciality if not already assigned
        let category = expert.category;
        if (!category) {
            const specialityLower = expert.speciality?.toLowerCase() || "";
            if (specialityLower.includes("pediatric")) {
                category = EExpertCategory.PEDIATRICIAN;
            } else if (specialityLower.includes("nutrition") || specialityLower.includes("diet")) {
                category = EExpertCategory.NUTRITIONIST;
            } else if (
                specialityLower.includes("lactation") ||
                specialityLower.includes("breastfeed")
            ) {
                category = EExpertCategory.LACTATION_CONSULTANT;
            } else {
                category = EExpertCategory.GYNECOLOGIST; // Default fallback
            }
        }

        // 3. Update the expert
        await expertModel.updateOne(
            { _id: expert._id },
            {
                $set: {
                    referralCode,
                    category,
                },
            },
        );
        updatedCount++;
        console.log(
            `Updated expert: ${expert.name} -> Code: ${referralCode}, Category: ${category}`,
        );
    }

    console.log(`Migration completed. Updated ${updatedCount} experts.`);
    return { updated: updatedCount, missing: 0 };
}
