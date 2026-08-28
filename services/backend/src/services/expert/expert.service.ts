import expertModel from "../../models/expert.model";
import UserModel from "../../models/user.model";
import { IExpert } from "../../types/expert.types";
import BaseService from "../base.service";

export class ExpertService extends BaseService<IExpert> {
    constructor() {
        super(expertModel);
    }

    /**
     * The active experts a given user is allowed to see.
     *
     * A user who signed up through an expert's referral code has that expert on
     * `referred_by_expert_id`. Within that expert's category she only ever sees her
     * own referrer — we never show her a competing expert in the same speciality.
     * Every other category stays fully visible.
     *
     * This is the single source of truth for that rule: the experts list endpoint
     * and the chatbot's expert suggestions both go through it. The chatbot's Python
     * pipeline mirrors it when building its prompt directory
     * (rag_chatbot/app/mcp/tools/get_experts_tool.py) — keep the two in step.
     */
    public getVisibleExperts = async (userId: string): Promise<IExpert[]> => {
        const experts: IExpert[] = await this.find({
            filter: {
                isActive: true,
            },
            populate: "category",
            // Never leaves the server. localizeExpert strips it too — this is the
            // belt to that braces, because a referral code now grants a subscription
            // and any new caller that forgets to localize must still not leak one.
            selectedKeys: ["-referralCode"],
        });

        const user = await UserModel.findById(userId);
        if (!user?.referred_by_expert_id) {
            return experts;
        }

        const referredExpert = experts.find(
            (e) => String(e._id) === String(user.referred_by_expert_id),
        );

        // No referring expert in the active list — she was deactivated or removed.
        // Fall back to showing everyone rather than hiding a whole category.
        if (!referredExpert) {
            return experts;
        }

        const referredCategoryId = this.getCategoryId(referredExpert);

        return experts.filter((e) => {
            if (String(e._id) === String(user.referred_by_expert_id)) return true;
            return this.getCategoryId(e) !== referredCategoryId;
        });
    };

    /**
     * Category id as a string, whether or not `category` has been populated.
     * Comparing populated categories directly would stringify the whole sub-document.
     */
    private getCategoryId = (expert: IExpert): string => {
        const category = expert.category as unknown as { _id?: unknown } | null;
        if (category && typeof category === "object" && "_id" in category) {
            return String(category._id);
        }
        return String(category);
    };
}
