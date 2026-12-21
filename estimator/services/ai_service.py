import os
import json
import logging
import time
from django.conf import settings
from PIL import Image
import google.generativeai as genai

logger = logging.getLogger(__name__)

class AIService:
    """Evaluates product condition via Gemini API, or falls back to rule-based scoring."""

    def __init__(self):
        self.api_key = os.getenv('GEMINI_API_KEY', getattr(settings, 'GEMINI_API_KEY', ''))
        self.model_name = os.getenv('GEMINI_MODEL', getattr(settings, 'GEMINI_MODEL', 'gemini-2.5-flash'))
        if self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.is_configured = True
            except Exception as e:
                logger.error(f"Failed to configure Gemini API: {e}")
                self.is_configured = False
        else:
            self.is_configured = False

    def analyze_product(self, category, product_details, image_path=None):
        """
        Analyze product specs, description, and optional image using Gemini AI.
        Falls back to rule-based analysis if API is not configured or fails.
        """
        start_time = time.time()
        if not self.is_configured:
            logger.info("GEMINI_API_KEY not configured, using rule-based condition scoring.")
            return self._generate_fallback_analysis(category, product_details, "Gemini API key not set; scored using product details.")

        try:
            prompt = f"""
You are an expert second-hand product evaluator and condition appraiser.
Analyze the following product details and optional product image to evaluate its physical & working condition, resale marketability, visible damage, and condition score (0-100).

Product Category: {category}
Brand: {product_details.get('brand', 'Unknown')}
Model: {product_details.get('model', product_details.get('furniture_type', 'Unknown'))}
Declared User Condition: {product_details.get('condition', 'Good')}
Product Age (Years): {product_details.get('current_age', product_details.get('age', 1))}
Battery Health / Usage: {product_details.get('battery_health', product_details.get('battery_condition', product_details.get('usage_level', 'Normal')))}
Screen / Body / Damage Details: {product_details.get('screen_condition', '')} {product_details.get('body_condition', '')} {product_details.get('damage_details', '')}
Additional Description: {product_details.get('additional_description', '')}

INSTRUCTIONS:
Respond ONLY with a single valid JSON object. Do not include markdown code block formatting like ```json ... ``` or extra text outside JSON.

Required JSON Structure:
{{
    "category": "{category}",
    "brand": "{product_details.get('brand', '')}",
    "model": "{product_details.get('model', product_details.get('furniture_type', ''))}",
    "condition": "Excellent | Very Good | Good | Fair | Poor",
    "condition_score": 75,
    "visible_damage": ["list of detected scratches, dents, wear, structural defects, etc."],
    "important_features": ["list of positive aspects like warranty, RAM, SSD, material, etc."],
    "missing_information": ["list of useful missing details"],
    "confidence": 85,
    "reason": "Detailed professional explanation of the condition score and visible issues."
}}
"""

            contents = [prompt]
            if image_path and os.path.exists(image_path):
                try:
                    img = Image.open(image_path)
                    contents.append(img)
                except Exception as img_err:
                    logger.warning(f"Failed to load image for Gemini analysis: {img_err}")

            model = genai.GenerativeModel(self.model_name)
            response = model.generate_content(contents)
            raw_text = response.text if hasattr(response, 'text') else str(response)

            cleaned_text = self._clean_json_text(raw_text)
            parsed_json = json.loads(cleaned_text)

            validated_data = self._validate_and_normalize(parsed_json, category, product_details)
            duration_ms = (time.time() - start_time) * 1000
            
            # Log to DB
            from estimator.db import db_manager
            db_manager.log_api_call("Gemini_AI_Service", success=True, duration_ms=duration_ms)

            return validated_data

        except Exception as e:
            logger.error(f"Gemini AI API call failed: {e}")
            from estimator.db import db_manager
            db_manager.log_api_call("Gemini_AI_Service", success=False, error_message=str(e))
            return self._generate_fallback_analysis(category, product_details, f"Live AI analysis unavailable ({str(e)}). Used fallback rule engine.")

    def _clean_json_text(self, text):
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        return text.strip()

    def _validate_and_normalize(self, data, category, product_details):
        # Clamp condition score to 0-100
        score = data.get('condition_score', 70)
        try:
            score = int(score)
            score = max(0, min(100, score))
        except (ValueError, TypeError):
            score = 70

        # Validate condition category score mapping
        if score >= 90:
            condition = "Excellent"
        elif score >= 75:
            condition = "Very Good"
        elif score >= 60:
            condition = "Good"
        elif score >= 40:
            condition = "Fair"
        else:
            condition = "Poor"

        confidence = data.get('confidence', 80)
        try:
            confidence = int(confidence)
            confidence = max(10, min(100, confidence))
        except (ValueError, TypeError):
            confidence = 80

        visible_damage = data.get('visible_damage', [])
        if not isinstance(visible_damage, list):
            visible_damage = [str(visible_damage)]

        important_features = data.get('important_features', [])
        if not isinstance(important_features, list):
            important_features = [str(important_features)]

        missing_info = data.get('missing_information', [])
        if not isinstance(missing_info, list):
            missing_info = [str(missing_info)]

        reason = data.get('reason', f"Product assessed in {condition} condition based on provided specifications.")

        return {
            "category": data.get("category", category),
            "brand": data.get("brand", product_details.get("brand", "")),
            "model": data.get("model", product_details.get("model", product_details.get("furniture_type", ""))),
            "condition": condition,
            "condition_score": score,
            "visible_damage": visible_damage,
            "important_features": important_features,
            "missing_information": missing_info,
            "confidence": confidence,
            "reason": reason,
            "is_ai_generated": True
        }

    def _generate_fallback_analysis(self, category, product_details, note=""):
        """Rule-based condition analysis fallback engine."""
        declared_cond = product_details.get('condition', 'Good').title()
        
        condition_map = {
            'Excellent': 92,
            'Very Good': 82,
            'Good': 68,
            'Fair': 50,
            'Poor': 28
        }
        base_score = condition_map.get(declared_cond, 68)

        # Deductions based on user reported issues
        visible_damage = []
        screen = product_details.get('screen_condition', '')
        body = product_details.get('body_condition', '')
        defects = product_details.get('damage_details', '')
        battery = product_details.get('battery_health', product_details.get('battery_condition', ''))

        if screen and 'scratch' in screen.lower():
            base_score -= 5
            visible_damage.append("Minor screen scratches reported")
        if screen and ('crack' in screen.lower() or 'broken' in screen.lower()):
            base_score -= 20
            visible_damage.append("Screen cracks or glass damage reported")
            
        if body and ('dent' in body.lower() or 'scratch' in body.lower()):
            base_score -= 6
            visible_damage.append("Body scratches or side dents reported")

        if defects and defects.strip():
            base_score -= 10
            visible_damage.append(f"Reported issue: {defects.strip()}")

        if battery and ('poor' in str(battery).lower() or (isinstance(battery, (int, str)) and str(battery).isdigit() and int(battery) < 75)):
            base_score -= 8
            visible_damage.append("Degraded battery capacity (< 75%)")

        base_score = max(15, min(98, base_score))

        if base_score >= 90:
            final_cond = "Excellent"
        elif base_score >= 75:
            final_cond = "Very Good"
        elif base_score >= 60:
            final_cond = "Good"
        elif base_score >= 40:
            final_cond = "Fair"
        else:
            final_cond = "Poor"

        features = []
        if product_details.get('warranty') and 'yes' in str(product_details.get('warranty')).lower():
            features.append("Active manufacturer warranty available")
        if product_details.get('accessories'):
            features.append(f"Includes original accessories: {product_details.get('accessories')}")

        missing = []
        if not product_details.get('original_purchase_price'):
            missing.append("Original invoice/purchase price not provided")

        reason = f"Condition score calculated from declared condition ({declared_cond}) and physical state inputs. {note}"

        return {
            "category": category,
            "brand": product_details.get('brand', 'Generic'),
            "model": product_details.get('model', product_details.get('furniture_type', 'Generic')),
            "condition": final_cond,
            "condition_score": base_score,
            "visible_damage": visible_damage if visible_damage else ["Normal signs of pre-owned usage"],
            "important_features": features if features else ["Standard pre-owned configuration"],
            "missing_information": missing,
            "confidence": 75,
            "reason": reason,
            "is_ai_generated": False
        }


ai_service = AIService()
