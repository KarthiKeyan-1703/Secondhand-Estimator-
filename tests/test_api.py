from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status

class RestAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_api_estimate_endpoint(self):
        url = reverse('api_estimate')
        payload = {
            "category": "Mobile",
            "product_details": {
                "brand": "Samsung",
                "model": "Galaxy S23",
                "original_purchase_price": 70000,
                "current_age": 2,
                "condition": "Good"
            }
        }
        response = self.client.post(url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('estimate_id', response.data)
        self.assertIn('estimate', response.data)

    def test_api_market_search_endpoint(self):
        url = reverse('api_market_search')
        payload = {
            "category": "Laptop",
            "brand": "Dell",
            "model": "Inspiron"
        }
        response = self.client.post(url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('summary', response.data)
