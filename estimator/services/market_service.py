import os
import json
import logging
import time
from abc import ABC, abstractmethod
from datetime import datetime
import numpy as np
import requests
from django.conf import settings
from estimator.services.currency_service import CurrencyService

logger = logging.getLogger(__name__)

class MarketDataProvider(ABC):
    """Base interface for marketplace listing providers."""

    @abstractmethod
    def search_comparable_listings(self, category, brand, model, query_extra=""):
        pass


class EbayMarketProvider(MarketDataProvider):
    """Fetches comparable listings via the eBay Browse API."""

    def __init__(self):
        self.client_id = os.getenv('EBAY_CLIENT_ID', getattr(settings, 'EBAY_CLIENT_ID', ''))
        self.client_secret = os.getenv('EBAY_CLIENT_SECRET', getattr(settings, 'EBAY_CLIENT_SECRET', ''))
        self.marketplace_id = os.getenv('EBAY_MARKETPLACE_ID', getattr(settings, 'EBAY_MARKETPLACE_ID', 'EBAY_US'))
        self.token = None
        self.token_expiry = 0

    def _get_access_token(self):
        if self.token and time.time() < self.token_expiry:
            return self.token

        if not self.client_id or not self.client_secret:
            return None

        url = "https://api.ebay.com/identity/v1/oauth2/token"
        headers = {
            "Content-Type": "application/x-www-form-urlencoded"
        }
        data = {
            "grant_type": "client_credentials",
            "scope": "https://api.ebay.com/oauth/api_scope"
        }
        try:
            res = requests.post(url, headers=headers, data=data, auth=(self.client_id, self.client_secret), timeout=5)
            if res.status_code == 200:
                payload = res.json()
                self.token = payload.get("access_token")
                self.token_expiry = time.time() + payload.get("expires_in", 7200) - 60
                return self.token
            else:
                logger.warning(f"eBay OAuth token fetch failed: {res.status_code} {res.text}")
                return None
        except Exception as e:
            logger.error(f"eBay OAuth connection exception: {e}")
            return None

    def search_comparable_listings(self, category, brand, model, query_extra=""):
        token = self._get_access_token()
        if not token:
            raise ValueError("eBay API credentials invalid or token unavailable.")

        search_query = f"{brand} {model}".strip()
        url = f"https://api.ebay.com/buy/browse/v1/item_summary/search?q={search_query}&limit=20"
        headers = {
            "Authorization": f"Bearer {token}",
            "X-EBAY-C-MARKETPLACE-ID": self.marketplace_id
        }

        start_time = time.time()
        res = requests.get(url, headers=headers, timeout=6)
        duration_ms = (time.time() - start_time) * 1000

        from estimator.db import db_manager
        if res.status_code != 200:
            db_manager.log_api_call("eBay_API_Search", success=False, error_message=res.text, status_code=res.status_code, duration_ms=duration_ms)
            raise ValueError(f"eBay search error HTTP {res.status_code}")

        db_manager.log_api_call("eBay_API_Search", success=True, status_code=200, duration_ms=duration_ms)
        data = res.json()
        item_summaries = data.get("itemSummaries", [])

        listings = []
        for item in item_summaries:
            price_obj = item.get("price", {})
            value = float(price_obj.get("value", 0))
            currency = price_obj.get("currency", "USD")

            # Normalize currency to INR
            inr_price = CurrencyService.convert_to_inr(value, currency)

            listings.append({
                "title": item.get("title", f"{brand} {model}"),
                "price": round(inr_price, 2),
                "currency": "INR",
                "original_price_str": f"{currency} {value:.2f}",
                "condition": item.get("condition", "Used"),
                "seller": item.get("seller", {}).get("username", "eBay Seller"),
                "source": "eBay Live Market API",
                "listing_url": item.get("itemWebUrl", "#"),
                "image_url": item.get("image", {}).get("imageUrl", ""),
                "retrieved_at": datetime.utcnow().isoformat()
            })

        return listings

class FallbackMarketProvider(MarketDataProvider):
    """Reads sample listings from data/fallback_market_data.json."""

    def __init__(self):
        self.fallback_file = os.path.join(settings.BASE_DIR, 'data', 'fallback_market_data.json')

    def search_comparable_listings(self, category, brand, model, query_extra=""):
        if not os.path.exists(self.fallback_file):
            logger.warning("Fallback dataset file missing. Generating dynamic baseline.")
            return self._generate_dynamic_fallback(category, brand, model)

        try:
            with open(self.fallback_file, 'r', encoding='utf-8') as f:
                items = json.load(f)

            filtered = []
            category_lower = category.lower()
            brand_lower = brand.lower() if brand else ""
            model_lower = model.lower() if model else ""

            for item in items:
                item_cat = item.get("category", "").lower()
                item_brand = item.get("brand", "").lower()
                item_model = item.get("model", "").lower()
                item_title = item.get("title", "").lower()

                # Match category
                if item_cat == category_lower or category_lower in item_cat:
                    # Match brand or model keyword
                    if (brand_lower and brand_lower in item_brand) or (model_lower and model_lower in item_model) or (brand_lower in item_title):
                        filtered.append(item)

            if not filtered:
                # Category match fallback
                filtered = [i for i in items if i.get("category", "").lower() == category_lower]

            if not filtered:
                filtered = items[:5]

            # Format items
            results = []
            for item in filtered:
                results.append({
                    "title": item.get("title", f"{brand} {model}"),
                    "price": float(item.get("price", 20000)),
                    "currency": "INR",
                    "condition": item.get("condition", "Good"),
                    "seller": item.get("seller", "Verified Seller"),
                    "source": "Demo Market Dataset",
                    "listing_url": item.get("listing_url", "#"),
                    "image_url": item.get("image_url", ""),
                    "retrieved_at": datetime.utcnow().isoformat()
                })
            return results

        except Exception as e:
            logger.error(f"Failed to read fallback dataset: {e}")
            return self._generate_dynamic_fallback(category, brand, model)

    def _generate_dynamic_fallback(self, category, brand, model):
        """Dynamic fallback list if JSON file is missing."""
        baseline_price = 25000
        if category.lower() == 'mobile':
            baseline_price = 22000
        elif category.lower() == 'laptop':
            baseline_price = 45000
        elif category.lower() == 'furniture':
            baseline_price = 15000

        variations = [0.85, 0.95, 1.0, 1.08, 1.15]
        results = []
        for idx, mult in enumerate(variations, start=1):
            p = round(baseline_price * mult, 2)
            results.append({
                "title": f"{brand} {model} (Option {idx})",
                "price": p,
                "currency": "INR",
                "condition": "Good",
                "seller": f"Refurbished Store {idx}",
                "source": "Demo Market Dataset",
                "listing_url": "#",
                "image_url": "",
                "retrieved_at": datetime.utcnow().isoformat()
            })
        return results

class MarketService:
    """Fetches comparable listings, strips outliers, and summarizes market prices."""

    def __init__(self):
        self.ebay_provider = EbayMarketProvider()
        self.fallback_provider = FallbackMarketProvider()

    def get_market_analysis(self, category, brand, model, query_extra=""):
        """
        Retrieves comparable listings, cleans outliers, calculates market statistics.
        Returns market listings list and market summary dictionary.
        """
        listings = []
        source_name = "eBay Live Market API"
        is_fallback = False

        # Attempt Live Market Provider (eBay)
        try:
            listings = self.ebay_provider.search_comparable_listings(category, brand, model, query_extra)
            if not listings or len(listings) < 2:
                logger.info("Live eBay market listings insufficient. Switching to fallback dataset.")
                listings = self.fallback_provider.search_comparable_listings(category, brand, model, query_extra)
                source_name = "Demo Market Dataset"
                is_fallback = True
        except Exception as e:
            logger.warning(f"Live market service unavailable ({e}). Using fallback market dataset.")
            listings = self.fallback_provider.search_comparable_listings(category, brand, model, query_extra)
            source_name = "Demo Market Dataset"
            is_fallback = True

        # Process and clean prices
        raw_prices = [float(item['price']) for item in listings if item.get('price') and float(item['price']) > 0]
        
        if not raw_prices:
            raw_prices = [25000.0]

        # IQR & Outlier Removal Pipeline
        cleaned_prices = self._remove_outliers_iqr(raw_prices)

        min_price = min(cleaned_prices)
        max_price = max(cleaned_prices)
        median_price = float(np.median(cleaned_prices))
        mean_price = float(np.mean(cleaned_prices))

        summary = {
            "total_listings": len(listings),
            "cleaned_count": len(cleaned_prices),
            "min_price": round(min_price, 2),
            "median_price": round(median_price, 2),
            "mean_price": round(mean_price, 2),
            "max_price": round(max_price, 2),
            "source": source_name,
            "is_fallback": is_fallback,
            "last_retrieved": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
        }

        return listings, summary

    def _remove_outliers_iqr(self, prices):
        """Drop extreme prices outside 1.5 * IQR."""
        if len(prices) <= 3:
            return prices

        arr = np.array(prices)
        q25, q75 = np.percentile(arr, 25), np.percentile(arr, 75)
        iqr = q75 - q25
        lower_bound = q25 - (1.5 * iqr)
        upper_bound = q75 + (1.5 * iqr)

        filtered = [p for p in prices if lower_bound <= p <= upper_bound]
        return filtered if filtered else prices


market_service = MarketService()
