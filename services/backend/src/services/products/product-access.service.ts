import { IProduct } from "../../types/products.types";
import { ESubscriptionTier } from "../../types/subscription.types";
import { ECapability, getRule } from "../entitlements/entitlement.config";

/**
 * Applies the tier's product entitlement.
 *
 * FREE sees the first N by (sortOrder, _id); the rest come back locked with the
 * affiliate link stripped. Blurring in the UI while shipping the link in the payload is
 * not a paywall — anyone reading the response gets the product regardless.
 */

export function redactProduct(product: IProduct): Partial<IProduct> {
    const { productAffiliateLink, ...rest } = product;
    void productAffiliateLink;
    return { ...rest, isLocked: true };
}

function toPlain(product: IProduct | any): IProduct {
    return product && typeof product.toObject === "function" ? product.toObject() : product;
}

export function applyProductEntitlements(
    products: IProduct[],
    tier: ESubscriptionTier,
): Array<IProduct | Partial<IProduct>> {
    const limit = getRule(tier, ECapability.PRODUCTS_VIEW).limit;

    if (limit == null) {
        return products.map(toPlain);
    }

    return products.map((raw, index) => {
        const product = toPlain(raw);
        return index < limit ? product : redactProduct(product);
    });
}

export function isProductUnlocked(
    productId: string,
    products: IProduct[],
    tier: ESubscriptionTier,
): boolean {
    const limit = getRule(tier, ECapability.PRODUCTS_VIEW).limit;
    if (limit == null) return true;

    const index = products.findIndex((p) => String(p._id) === String(productId));
    return index > -1 && index < limit;
}
