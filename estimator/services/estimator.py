import logging

logger = logging.getLogger(__name__)

class CategoryDepreciationConfig:
    """Category-specific parameters for depreciation & adjustment weighting."""
    CONFIG = {
        "mobile": {
            "annual_depreciation": 0.22,  # 22% per year
            "max_depreciation": 0.75,     # capped at 75% max age loss
            "condition_weight": 0.25,     # 25% max variation on condition
            "warranty_bonus": 0.08,       # 8% price bonus for active warranty
            "accessory_bonus": 0.04,      # 4% bonus for box/charger
            "high_usage_penalty": 0.06    # 6% penalty for heavy usage
        },
        "laptop": {
            "annual_depreciation": 0.18,  # 18% per year
            "max_depreciation": 0.70,     # capped at 70% max age loss
            "condition_weight": 0.20,
            "warranty_bonus": 0.10,       # 10% bonus for active warranty
            "accessory_bonus": 0.05,      # 5% for charger/bag/mouse
            "high_usage_penalty": 0.05
        },
        "furniture": {
            "annual_depreciation": 0.12,  # 12% per year
            "max_depreciation": 0.65,
            "condition_weight": 0.30,     # Furniture value depends heavily on physical state
            "warranty_bonus": 0.03,
            "accessory_bonus": 0.02,
            "high_usage_penalty": 0.08
        }
    }

    @classmethod
    def get_config(cls, category):
        cat_key = str(category).strip().lower()
        return cls.CONFIG.get(cat_key, cls.CONFIG["mobile"])


class ResalePriceEstimator:
    """Combines category depreciation rules, market medians, and optional ML predictions."""

    def calculate_estimate(self, product_data, ai_analysis, market_summary, ml_prediction=None):
        category = product_data.get('category', 'Mobile').lower()
        cfg = CategoryDepreciationConfig.get_config(category)

        orig_price = float(product_data.get('original_purchase_price') or 0)
        age_years = float(product_data.get('current_age') or product_data.get('age') or 1)
        market_median = float(market_summary.get('median_price', 0))

        # Blend with the original price so used items never estimate above what they cost new.
        dep_factor = min(cfg["max_depreciation"], age_years * cfg["annual_depreciation"])

        if orig_price > 0:
            orig_depreciated = orig_price * (1.0 - dep_factor)
            if market_median > 0:
                capped_market = min(market_median, orig_price * 0.90)
                base_market_price = (orig_depreciated * 0.80) + (capped_market * 0.20)
            else:
                base_market_price = orig_depreciated
        elif market_median > 0:
            base_market_price = market_median
        else:
            base_market_price = 15000.0

        condition_score = float(ai_analysis.get('condition_score', 70))
        score_diff_ratio = (condition_score - 70) / 100.0
        condition_adjustment = base_market_price * score_diff_ratio * cfg["condition_weight"]

        # Compare against a 2-year baseline age
        age_diff = age_years - 2.0
        age_adjustment = -1 * (base_market_price * (age_diff * (cfg["annual_depreciation"] / 2.5)))
        max_age_adj = base_market_price * 0.35
        age_adjustment = max(-max_age_adj, min(max_age_adj, age_adjustment))

        has_warranty = str(product_data.get('warranty_availability') or product_data.get('warranty') or '').lower()
        if 'yes' in has_warranty or 'active' in has_warranty or 'valid' in has_warranty:
            warranty_adjustment = base_market_price * cfg["warranty_bonus"]
        else:
            warranty_adjustment = 0.0

        accessories = str(product_data.get('accessories') or '').strip()
        if accessories and len(accessories) > 3 and 'none' not in accessories.lower():
            accessory_adjustment = base_market_price * cfg["accessory_bonus"]
        else:
            accessory_adjustment = 0.0

        usage = str(product_data.get('usage_level') or '').lower()
        if 'heavy' in usage or 'rough' in usage:
            demand_adjustment = -1 * (base_market_price * cfg["high_usage_penalty"])
        elif 'light' in usage or 'rarely' in usage:
            demand_adjustment = base_market_price * 0.03
        else:
            demand_adjustment = 0.0

        location = str(product_data.get('location') or '').lower()
        metro_cities = ['mumbai', 'delhi', 'bangalore', 'bengaluru', 'chennai', 'hyderabad', 'pune', 'kolkata']
        if any(city in location for city in metro_cities):
            location_adjustment = base_market_price * 0.02
        else:
            location_adjustment = 0.0

        calculated_price = (
            base_market_price +
            condition_adjustment +
            age_adjustment +
            warranty_adjustment +
            accessory_adjustment +
            demand_adjustment +
            location_adjustment
        )

        # Blend in ML estimate when available (70% rule-based / 30% model)
        if ml_prediction and ml_prediction > 0:
            if orig_price > 0:
                ml_prediction = min(ml_prediction, orig_price * 0.95)
            final_estimated_price = (calculated_price * 0.70) + (ml_prediction * 0.30)
            ml_used = True
        else:
            final_estimated_price = calculated_price
            ml_used = False

        # Keep resale estimate capped at 95% of original purchase price
        if orig_price > 0:
            max_resale_cap = orig_price * 0.95
            final_estimated_price = min(final_estimated_price, max_resale_cap)
            min_floor = min(orig_price * 0.15, 200.0)
            final_estimated_price = max(min_floor, final_estimated_price)
        else:
            final_estimated_price = max(500.0, final_estimated_price)

        final_estimated_price = round(final_estimated_price, -1) if final_estimated_price >= 100 else round(final_estimated_price, 0)

        quick_sale_price = round(final_estimated_price * 0.88, -1) if final_estimated_price >= 100 else round(final_estimated_price * 0.88, 0)
        recommended_listing_price = round(final_estimated_price * 1.06, -1) if final_estimated_price >= 100 else round(final_estimated_price * 1.06, 0)
        min_price = round(final_estimated_price * 0.85, -1) if final_estimated_price >= 100 else round(final_estimated_price * 0.85, 0)
        max_price = round(final_estimated_price * 1.12, -1) if final_estimated_price >= 100 else round(final_estimated_price * 1.12, 0)

        if orig_price > 0:
            recommended_listing_price = min(recommended_listing_price, orig_price * 0.98)
            max_price = min(max_price, orig_price)

        confidence_score = self._calculate_confidence(
            market_summary=market_summary,
            ai_analysis=ai_analysis,
            product_data=product_data,
            ml_used=ml_used
        )

        explanation = self._build_explanation(
            base_market_price=base_market_price,
            condition_adjustment=condition_adjustment,
            age_adjustment=age_adjustment,
            warranty_adjustment=warranty_adjustment,
            accessory_adjustment=accessory_adjustment,
            demand_adjustment=demand_adjustment,
            location_adjustment=location_adjustment,
            final_price=final_estimated_price,
            condition_score=condition_score,
            has_warranty=has_warranty,
            market_summary=market_summary
        )

        return {
            "base_market_price": round(base_market_price, 2),
            "condition_adjustment": round(condition_adjustment, 2),
            "age_adjustment": round(age_adjustment, 2),
            "warranty_adjustment": round(warranty_adjustment, 2),
            "accessory_adjustment": round(accessory_adjustment, 2),
            "demand_adjustment": round(demand_adjustment, 2),
            "location_adjustment": round(location_adjustment, 2),
            "estimated_price": float(final_estimated_price),
            "quick_sale_price": float(quick_sale_price),
            "recommended_listing_price": float(recommended_listing_price),
            "minimum_price": float(min_price),
            "maximum_price": float(max_price),
            "confidence_score": confidence_score,
            "explanation": explanation,
            "ml_used": ml_used,
            "disclaimer": "This is an approximate resale-value estimate based on available product and market information."
        }

    def _calculate_confidence(self, market_summary, ai_analysis, product_data, ml_used):
        """Calculates transparent multi-factor confidence percentage (0-100%)."""
        confidence = 50.0

        # Market data density bonus
        total_listings = market_summary.get('total_listings', 0)
        if total_listings >= 10:
            confidence += 20.0
        elif total_listings >= 5:
            confidence += 12.0
        elif total_listings >= 1:
            confidence += 6.0

        # AI Condition confidence bonus
        ai_conf = ai_analysis.get('confidence', 75)
        confidence += (ai_conf * 0.15)

        # Data completeness check
        if product_data.get('original_purchase_price'):
            confidence += 5.0
        if product_data.get('brand') and product_data.get('model'):
            confidence += 5.0
        if ml_used:
            confidence += 5.0

        return max(35, min(95, int(round(confidence))))

    def _build_explanation(self, base_market_price, condition_adjustment, age_adjustment,
                           warranty_adjustment, accessory_adjustment, demand_adjustment,
                           location_adjustment, final_price, condition_score, has_warranty, market_summary):
        """Generates clear mathematical factor explanations."""
        factors = []

        factors.append(f"Base Market Reference: Initial baseline calculated from comparable market listings (₹{base_market_price:,.2f}).")

        if condition_adjustment >= 0:
            factors.append(f"Condition Score ({int(condition_score)}/100): Added +₹{condition_adjustment:,.2f} due to good physical condition.")
        else:
            factors.append(f"Condition Score ({int(condition_score)}/100): Deducted -₹{abs(condition_adjustment):,.2f} for reported wear and defects.")

        if age_adjustment >= 0:
            factors.append(f"Product Age: Added +₹{age_adjustment:,.2f} because the item is relatively newer than average market items.")
        else:
            factors.append(f"Product Age Depreciation: Deducted -₹{abs(age_adjustment):,.2f} based on annual age usage.")

        if warranty_adjustment > 0:
            factors.append(f"Active Warranty: Added +₹{warranty_adjustment:,.2f} for active warranty protection.")

        if accessory_adjustment > 0:
            factors.append(f"Accessories: Added +₹{accessory_adjustment:,.2f} for included original accessories.")

        summary_note = "Your product is estimated competitively based on recent market comparable listings and detailed condition scoring."
        if condition_score >= 80:
            summary_note = "Your product is estimated above average similar listings because it is in excellent condition."

        return {
            "factors": factors,
            "summary_note": summary_note
        }


estimator_service = ResalePriceEstimator()
