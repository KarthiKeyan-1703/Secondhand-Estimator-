from django.test import TestCase
from estimator.services.market_service import MarketService, FallbackMarketProvider

class MarketServiceTest(TestCase):
    def setUp(self):
        self.market_service = MarketService()
        self.fallback_provider = FallbackMarketProvider()

    def test_outlier_removal_iqr(self):
        prices = [10000, 24000, 25000, 26000, 25500, 150000] # 150,000 is outlier
        cleaned = self.market_service._remove_outliers_iqr(prices)
        self.assertNotIn(150000, cleaned)

    def test_fallback_market_provider(self):
        listings = self.fallback_provider.search_comparable_listings('Mobile', 'Samsung', 'Galaxy')
        self.assertGreater(len(listings), 0)
        self.assertIn('price', listings[0])
