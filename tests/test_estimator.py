from django.test import TestCase
from estimator.services.estimator import ResalePriceEstimator

class EstimatorServiceTest(TestCase):
    def setUp(self):
        self.estimator = ResalePriceEstimator()

    def test_calculate_estimate_valid_positive_resale(self):
        product_data = {
            'category': 'Mobile',
            'brand': 'Samsung',
            'model': 'Galaxy S23',
            'original_purchase_price': 50000,
            'current_age': 2,
            'condition': 'Good',
            'warranty': 'No',
            'usage_level': 'Normal'
        }
        ai_analysis = {
            'condition_score': 75,
            'confidence': 85
        }
        market_summary = {
            'median_price': 25000,
            'total_listings': 10
        }

        result = self.estimator.calculate_estimate(product_data, ai_analysis, market_summary)

        self.assertIn('estimated_price', result)
        self.assertGreater(result['estimated_price'], 0)
        self.assertGreaterEqual(result['confidence_score'], 0)
        self.assertLessEqual(result['confidence_score'], 100)
        self.assertGreaterEqual(result['recommended_listing_price'], result['estimated_price'])
        self.assertLessEqual(result['quick_sale_price'], result['estimated_price'])

    def test_disclaimer_presence(self):
        product_data = {'category': 'Laptop', 'original_purchase_price': 60000, 'current_age': 1}
        ai_analysis = {'condition_score': 80, 'confidence': 90}
        market_summary = {'median_price': 40000, 'total_listings': 5}

        result = self.estimator.calculate_estimate(product_data, ai_analysis, market_summary)
        self.assertIn("approximate resale-value estimate", result['disclaimer'].lower())
