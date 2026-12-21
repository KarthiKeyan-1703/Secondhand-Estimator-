from django.test import TestCase
from estimator.services.ai_service import AIService

class AIServiceTest(TestCase):
    def setUp(self):
        self.ai_service = AIService()

    def test_json_cleaner(self):
        raw = "```json\n{\"condition_score\": 85, \"condition\": \"Very Good\"}\n```"
        cleaned = self.ai_service._clean_json_text(raw)
        self.assertEqual(cleaned, "{\"condition_score\": 85, \"condition\": \"Very Good\"}")

    def test_score_normalization_and_bounds(self):
        mock_data = {
            "condition_score": 150, # Out of bounds
            "confidence": 90,
            "visible_damage": ["Minor scratch"]
        }
        validated = self.ai_service._validate_and_normalize(mock_data, "Mobile", {"brand": "Apple"})
        self.assertLessEqual(validated['condition_score'], 100)
        self.assertEqual(validated['condition'], 'Excellent')
