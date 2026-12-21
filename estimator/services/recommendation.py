class SellerRecommendationService:
    """Builds pricing targets and category-specific listing tips for sellers."""

    @staticmethod
    def generate_recommendations(category, product_details, estimate_result):
        rec_listing = estimate_result.get('recommended_listing_price', 0)
        quick_sale = estimate_result.get('quick_sale_price', 0)
        est_val = estimate_result.get('estimated_price', 0)

        negotiation_min = round(quick_sale, -1)
        negotiation_max = round(rec_listing, -1)

        category_lower = str(category).lower()
        tips = []

        # Generic best practice tips
        tips.append("Upload at least 3-4 clear, high-resolution photos under good lighting.")
        tips.append("Disclose all scratches, blemishes, or defects honestly to build buyer trust.")

        # Category-specific recommendations
        if category_lower == 'mobile':
            tips.append("Mention battery health percentage explicitly in your title and description.")
            if product_details.get('accessories'):
                tips.append("Highlight original box, fast charger, and SIM ejector tool to justify premium price.")
            if 'yes' in str(product_details.get('warranty', '')).lower():
                tips.append("Attach purchase invoice proof showing valid brand warranty.")
            tips.append("Perform a full factory reset and wipe personal data before handing over to buyer.")

        elif category_lower == 'laptop':
            tips.append("Specify exact CPU, RAM, and SSD storage specs clearly in the first paragraph.")
            if product_details.get('battery_condition'):
                tips.append("State battery backup runtime (hours) or cycle count.")
            tips.append("Include original OEM power adapter/charging brick.")
            tips.append("Clean keyboard, trackpad, and screen gently with micro-fiber before taking photos.")

        elif category_lower == 'furniture':
            tips.append("Provide precise measurements (Length x Width x Height) in inches/centimeters.")
            tips.append("Specify wood type or upholstery material (e.g. Teak Wood, Solid Oak, Leatherette).")
            tips.append("Clarify whether disassembly or pickup assistance is provided by seller.")
            tips.append("Take close-up photos of joints, cushions, and surface finish.")

        strategy = {
            "recommended_listing_price": rec_listing,
            "quick_sale_price": quick_sale,
            "estimated_value": est_val,
            "expected_negotiation_range": f"₹{negotiation_min:,.0f} – ₹{negotiation_max:,.0f}",
            "selling_tips": tips
        }

        return strategy
