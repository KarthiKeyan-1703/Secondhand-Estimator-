# ValuMate AI — Second-Hand Product Value Estimator

A Django web app and REST API for estimating fair resale prices on used **mobiles**, **laptops**, and **furniture**.

It takes the product details you enter (plus an optional photo), scores the item's condition, pulls comparable listings, and combines category depreciation rules with a Random Forest regression model to suggest a resale range and listing strategy.

> Note: Estimates are approximate and meant as a pricing guide based on available product and market data.

## Features

- Category-specific estimation forms for Mobile, Laptop, and Furniture
- Optional image upload with condition scoring (Google Gemini API when configured, rule-based fallback otherwise)
- Comparable market price lookup via eBay Browse API with local JSON fallback (`data/fallback_market_data.json`)
- IQR outlier filtering before computing market median and spread
- Hybrid price calculation combining depreciation rules, market median, and a `scikit-learn` Random Forest model
- User accounts, valuation history, side-by-side product comparison, target price alerts, and an admin overview
- REST API endpoints built with Django REST Framework

## Stack

- **Backend:** Python 3.11+, Django 5, Django REST Framework
- **Storage:** SQLite (auth & sessions) + MongoDB via `pymongo` (with in-memory fallback when MongoDB isn't running)
- **ML / AI:** `scikit-learn`, `pandas`, `numpy`, `joblib`, `google-generativeai`
- **Frontend:** Django templates, Bootstrap 5, Chart.js, FontAwesome

## Local Setup (Windows)

```cmd
cd secondhand_estimator
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python ml/train_model.py
python manage.py runserver
```

Then open `http://127.0.0.1:8000/`.

### Environment Variables

All external services are optional — if you leave the API keys blank in `.env`, the app runs using local fallback logic:

- `GEMINI_API_KEY`: enables Gemini condition analysis (falls back to rule-based scoring)
- `EBAY_CLIENT_ID` / `EBAY_CLIENT_SECRET`: enables live eBay Browse API search (falls back to `data/fallback_market_data.json`)
- `MONGODB_URI` / `MONGODB_DB`: MongoDB connection settings (falls back to in-memory storage if unreachable)

## Running Tests

```cmd
python manage.py test tests
```

## API Endpoints

- `POST /api/register/` — Register a new user
- `POST /api/login/` — Log in and start a session
- `POST /api/estimate/` — Run condition analysis and return a price estimate
- `POST /api/ai-analyze/` — Condition scoring only
- `POST /api/market-search/` — Search comparable market listings
- `GET /api/market-data/` — Public market data query
- `GET /api/estimate/<id>/` — Fetch a saved estimate
- `GET /api/history/` — List the logged-in user's estimates
- `DELETE /api/history/<id>/` — Delete a history entry
- `POST /api/compare/` — Compare two estimates side by side
- `GET /api/dashboard/` — User dashboard summary
- `POST /api/track-product/` — Create a target price alert
- `GET /api/profile/` — Current user profile

## Notes & Limitations

- Image scoring only sees visible surface wear; it can't catch internal hardware issues.
- Market listings reflect asking prices rather than final negotiated sale prices.
- Local demand and pricing vary by city and season.
- The included training dataset (`data/training_data.csv`) is small and mainly intended to demonstrate the ML pipeline.
