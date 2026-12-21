import uuid
import json
from datetime import datetime
from django.shortcuts import render, redirect
from django.contrib.auth import login as auth_login, logout as auth_logout, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.conf import settings
from django.core.files.storage import FileSystemStorage

from estimator.forms import (
    MobileEstimateForm, LaptopEstimateForm, FurnitureEstimateForm,
    RegistrationForm, LoginForm
)
from estimator.db import db_manager
from estimator.services.ai_service import ai_service
from estimator.services.market_service import market_service
from estimator.services.estimator import estimator_service
from estimator.services.recommendation import SellerRecommendationService
from estimator.services.currency_service import CurrencyService
from ml.predict import ml_predictor

def home(request):
    return render(request, 'home.html')

def about(request):
    return render(request, 'about.html')

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            name = form.cleaned_data['name']

            if User.objects.filter(username=username).exists():
                form.add_error('username', 'Username already exists.')
            elif User.objects.filter(email=email).exists():
                form.add_error('email', 'Email already registered.')
            else:
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=name
                )
                # Store user in MongoDB collection
                db_manager.insert_one('users', {
                    'django_user_id': user.id,
                    'username': username,
                    'email': email,
                    'name': name,
                    'created_at': datetime.utcnow().isoformat()
                })

                auth_login(request, user)
                messages.success(request, f"Welcome {name}! Your account has been registered successfully.")
                return redirect('dashboard')
    else:
        form = RegistrationForm()
    return render(request, 'register.html', {'form': form})

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            val = form.cleaned_data['username_or_email']
            password = form.cleaned_data['password']

            username = val
            if '@' in val:
                u_obj = User.objects.filter(email=val).first()
                if u_obj:
                    username = u_obj.username

            user = authenticate(request, username=username, password=password)
            if user is not None:
                auth_login(request, user)
                messages.success(request, f"Welcome back, {user.username}!")
                next_url = request.GET.get('next', 'dashboard')
                return redirect(next_url)
            else:
                messages.error(request, "Invalid username/email or password.")
    else:
        form = LoginForm()
    return render(request, 'login.html', {'form': form})

def logout_view(request):
    auth_logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('home')

@login_required
def dashboard(request):
    user_id = str(request.user.id)
    estimates = db_manager.find('estimates', query={'user_id': user_id}, limit=10, sort_key='created_at', sort_dir=-1)

    total_estimates = len(estimates)
    category_counts = {'Mobile': 0, 'Laptop': 0, 'Furniture': 0}
    total_value = 0.0

    for est in estimates:
        cat = est.get('category', 'Mobile')
        category_counts[cat] = category_counts.get(cat, 0) + 1
        total_value += float(est.get('estimated_price', 0))

    avg_value = (total_value / total_estimates) if total_estimates > 0 else 0.0

    # Format values for display
    for est in estimates:
        est['formatted_price'] = CurrencyService.format_inr(est.get('estimated_price', 0))

    context = {
        'estimates': estimates,
        'total_estimates': total_estimates,
        'category_counts': category_counts,
        'avg_value_formatted': CurrencyService.format_inr(avg_value),
        'user_name': request.user.first_name or request.user.username
    }
    return render(request, 'dashboard.html', context)

def estimate_product(request):
    category = request.GET.get('category', 'Mobile').title()
    if category not in ['Mobile', 'Laptop', 'Furniture']:
        category = 'Mobile'

    mobile_form = MobileEstimateForm(prefix='mobile')
    laptop_form = LaptopEstimateForm(prefix='laptop')
    furniture_form = FurnitureEstimateForm(prefix='furniture')

    if request.method == 'POST':
        selected_cat = request.POST.get('selected_category', 'Mobile').title()
        if selected_cat in ['Mobile', 'Laptop', 'Furniture']:
            category = selected_cat

        image_path = None
        image_url = None

        # Handle file upload if present
        if request.FILES.get('product_image') or request.FILES.get('mobile-product_image') or request.FILES.get('laptop-product_image') or request.FILES.get('furniture-product_image'):
            uploaded_file = (
                request.FILES.get('product_image') or
                request.FILES.get('mobile-product_image') or
                request.FILES.get('laptop-product_image') or
                request.FILES.get('furniture-product_image')
            )
            fs = FileSystemStorage(location=settings.MEDIA_ROOT, base_url=settings.MEDIA_URL)
            filename = fs.save(f"products/{uuid.uuid4().hex[:8]}_{uploaded_file.name}", uploaded_file)
            image_path = fs.path(filename)
            image_url = fs.url(filename)

        product_details = {}

        if selected_cat == 'Mobile':
            mobile_form = MobileEstimateForm(request.POST, request.FILES, prefix='mobile')
            if mobile_form.is_valid():
                product_details = mobile_form.cleaned_data
            else:
                messages.error(request, "Please correct the highlighted errors in the Mobile estimation form.")
        elif selected_cat == 'Laptop':
            laptop_form = LaptopEstimateForm(request.POST, request.FILES, prefix='laptop')
            if laptop_form.is_valid():
                product_details = laptop_form.cleaned_data
            else:
                messages.error(request, "Please correct the highlighted errors in the Laptop estimation form.")
        elif selected_cat == 'Furniture':
            furniture_form = FurnitureEstimateForm(request.POST, request.FILES, prefix='furniture')
            if furniture_form.is_valid():
                product_details = furniture_form.cleaned_data
            else:
                messages.error(request, "Please correct the highlighted errors in the Furniture estimation form.")

        if product_details:
            # Clean non-serializable fields
            if 'product_image' in product_details:
                del product_details['product_image']

            brand = product_details.get('brand', 'Generic')
            model = product_details.get('model', product_details.get('furniture_type', 'Generic'))

            user_id = str(request.user.id) if request.user.is_authenticated else "anonymous"
            product_doc = db_manager.insert_one('products', {
                'user_id': user_id,
                'category': selected_cat,
                'product_details': product_details,
                'image_path': image_path,
                'image_url': image_url,
                'created_at': datetime.utcnow().isoformat()
            })
            product_id = product_doc['_id']

            ai_res = ai_service.analyze_product(selected_cat, product_details, image_path)
            db_manager.insert_one('ai_analysis', {
                'product_id': product_id,
                'detected_category': ai_res.get('category'),
                'extracted_brand': ai_res.get('brand'),
                'extracted_model': ai_res.get('model'),
                'detected_condition': ai_res.get('condition'),
                'condition_score': ai_res.get('condition_score'),
                'visible_damage': ai_res.get('visible_damage'),
                'missing_information': ai_res.get('missing_information'),
                'confidence': ai_res.get('confidence'),
                'ai_reason': ai_res.get('reason'),
                'created_at': datetime.utcnow().isoformat()
            })

            market_listings, market_summary = market_service.get_market_analysis(selected_cat, brand, model)
            for m_item in market_listings:
                m_item['product_id'] = product_id
                db_manager.insert_one('market_listings', m_item)

            ml_pred = ml_predictor.predict_price({
                'category': selected_cat,
                'brand': brand,
                'age': product_details.get('current_age', product_details.get('age', 1.5)),
                'original_price': product_details.get('original_purchase_price', 30000),
                'condition_score': ai_res.get('condition_score', 75),
                'warranty': product_details.get('warranty_availability', product_details.get('warranty', 'No')),
                'usage': product_details.get('usage_level', 'Normal'),
                'market_median': market_summary.get('median_price', 20000)
            })

            estimation_result = estimator_service.calculate_estimate(
                product_data=product_details,
                ai_analysis=ai_res,
                market_summary=market_summary,
                ml_prediction=ml_pred
            )

            estimate_doc = db_manager.insert_one('estimates', {
                'user_id': user_id,
                'product_id': product_id,
                'category': selected_cat,
                'brand': brand,
                'model': model,
                'base_market_price': estimation_result['base_market_price'],
                'condition_adjustment': estimation_result['condition_adjustment'],
                'age_adjustment': estimation_result['age_adjustment'],
                'warranty_adjustment': estimation_result['warranty_adjustment'],
                'accessory_adjustment': estimation_result['accessory_adjustment'],
                'demand_adjustment': estimation_result['demand_adjustment'],
                'location_adjustment': estimation_result['location_adjustment'],
                'estimated_price': estimation_result['estimated_price'],
                'minimum_price': estimation_result['minimum_price'],
                'maximum_price': estimation_result['maximum_price'],
                'quick_sale_price': estimation_result['quick_sale_price'],
                'recommended_listing_price': estimation_result['recommended_listing_price'],
                'confidence_score': estimation_result['confidence_score'],
                'explanation': estimation_result['explanation'],
                'created_at': datetime.utcnow().isoformat()
            })
            estimate_id = estimate_doc['_id']

            db_manager.insert_one('estimate_history', {
                'user_id': user_id,
                'estimate_id': estimate_id,
                'category': selected_cat,
                'brand': brand,
                'model': model,
                'estimated_price': estimation_result['estimated_price'],
                'market_median': market_summary['median_price'],
                'created_at': datetime.utcnow().isoformat()
            })

            return redirect('result', estimate_id=estimate_id)

    context = {
        'selected_category': category,
        'mobile_form': mobile_form,
        'laptop_form': laptop_form,
        'furniture_form': furniture_form,
    }
    return render(request, 'estimate.html', context)

def result_view(request, estimate_id):
    estimate = db_manager.find_one('estimates', {'_id': estimate_id})
    if not estimate:
        messages.error(request, "Estimate record not found.")
        return redirect('estimate')

    product = db_manager.find_one('products', {'_id': estimate.get('product_id')}) or {}
    ai_doc = db_manager.find_one('ai_analysis', {'product_id': estimate.get('product_id')}) or {}
    market_listings = db_manager.find('market_listings', query={'product_id': estimate.get('product_id')}, limit=20)

    # Format numbers as currency
    est_price_fmt = CurrencyService.format_inr(estimate.get('estimated_price'))
    quick_sale_fmt = CurrencyService.format_inr(estimate.get('quick_sale_price'))
    rec_listing_fmt = CurrencyService.format_inr(estimate.get('recommended_listing_price'))
    min_price_fmt = CurrencyService.format_inr(estimate.get('minimum_price'))
    max_price_fmt = CurrencyService.format_inr(estimate.get('maximum_price'))

    # Market statistics calculation
    prices = [float(m.get('price', 0)) for m in market_listings if m.get('price')]
    market_median = float(estimate.get('base_market_price', 0))
    min_market = min(prices) if prices else market_median * 0.85
    max_market = max(prices) if prices else market_median * 1.15

    # Seller recommendation
    recommendations = SellerRecommendationService.generate_recommendations(
        estimate.get('category', 'Mobile'),
        product.get('product_details', {}),
        estimate
    )

    # Chart data for comparable listings
    chart_labels = [m.get('title', f"Item {idx+1}")[:20] for idx, m in enumerate(market_listings[:10])]
    chart_prices = [m.get('price', 0) for m in market_listings[:10]]

    context = {
        'estimate': estimate,
        'product': product,
        'ai_doc': ai_doc,
        'market_listings': market_listings,
        'est_price_fmt': est_price_fmt,
        'quick_sale_fmt': quick_sale_fmt,
        'rec_listing_fmt': rec_listing_fmt,
        'min_price_fmt': min_price_fmt,
        'max_price_fmt': max_price_fmt,
        'min_market_fmt': CurrencyService.format_inr(min_market),
        'max_market_fmt': CurrencyService.format_inr(max_market),
        'market_median_fmt': CurrencyService.format_inr(market_median),
        'recommendations': recommendations,
        'chart_labels_json': json.dumps(chart_labels),
        'chart_prices_json': json.dumps(chart_prices),
    }
    return render(request, 'result.html', context)

def ai_result_view(request, product_id):
    """Standalone AI Condition Analysis Detail View."""
    ai_doc = db_manager.find_one('ai_analysis', {'product_id': product_id})
    product = db_manager.find_one('products', {'_id': product_id})
    if not ai_doc:
        messages.error(request, "AI analysis record not found.")
        return redirect('dashboard')

    return render(request, 'ai_result.html', {'ai_doc': ai_doc, 'product': product})

def market_comparison_view(request, estimate_id):
    """Detailed Market Comparison Page."""
    estimate = db_manager.find_one('estimates', {'_id': estimate_id})
    if not estimate:
        messages.error(request, "Estimate not found.")
        return redirect('dashboard')

    market_listings = db_manager.find('market_listings', query={'product_id': estimate.get('product_id')})
    
    # Chart.js data
    labels = [m.get('title', 'Item')[:25] for m in market_listings]
    prices = [m.get('price', 0) for m in market_listings]

    context = {
        'estimate': estimate,
        'market_listings': market_listings,
        'labels_json': json.dumps(labels),
        'prices_json': json.dumps(prices),
        'estimated_price': estimate.get('estimated_price', 0)
    }
    return render(request, 'market_comparison.html', context)

@login_required
def estimate_history(request):
    """User History List View."""
    user_id = str(request.user.id)
    history_items = db_manager.find('estimates', query={'user_id': user_id}, sort_key='created_at', sort_dir=-1)

    for item in history_items:
        item['formatted_price'] = CurrencyService.format_inr(item.get('estimated_price'))
        item['formatted_rec'] = CurrencyService.format_inr(item.get('recommended_listing_price'))

    # Time series chart data if multiple estimates exist
    time_series_labels = [item.get('created_at', '')[:10] for item in reversed(history_items)]
    time_series_prices = [item.get('estimated_price', 0) for item in reversed(history_items)]

    context = {
        'history_items': history_items,
        'ts_labels_json': json.dumps(time_series_labels),
        'ts_prices_json': json.dumps(time_series_prices)
    }
    return render(request, 'history.html', context)

@login_required
def history_detail(request, estimate_id):
    """Single History Record Detail View."""
    return result_view(request, estimate_id)

@login_required
def delete_history(request, estimate_id):
    """Delete an estimate from user history."""
    user_id = str(request.user.id)
    db_manager.delete_one('estimates', {'_id': estimate_id, 'user_id': user_id})
    messages.success(request, "Estimate history entry deleted successfully.")
    return redirect('history')

def compare_products_view(request):
    user_id = str(request.user.id) if request.user.is_authenticated else "anonymous"
    user_estimates = db_manager.find('estimates', query={'user_id': user_id}) if request.user.is_authenticated else db_manager.find('estimates', limit=10)

    est1 = None
    est2 = None
    recommendation_text = ""

    if request.method == 'POST':
        id1 = request.POST.get('estimate_1')
        id2 = request.POST.get('estimate_2')

        if id1 and id2:
            est1 = db_manager.find_one('estimates', {'_id': id1})
            est2 = db_manager.find_one('estimates', {'_id': id2})

            if est1 and est2:
                p1 = est1.get('estimated_price', 0)
                p2 = est2.get('estimated_price', 0)
                if p1 > p2:
                    diff = p1 - p2
                    recommendation_text = f"Product A ({est1.get('brand')} {est1.get('model')}) has a higher estimated resale value by {CurrencyService.format_inr(diff)}."
                elif p2 > p1:
                    diff = p2 - p1
                    recommendation_text = f"Product B ({est2.get('brand')} {est2.get('model')}) has a higher estimated resale value by {CurrencyService.format_inr(diff)}."
                else:
                    recommendation_text = "Both products have identical estimated resale values."

    context = {
        'user_estimates': user_estimates,
        'est1': est1,
        'est2': est2,
        'recommendation_text': recommendation_text
    }
    return render(request, 'comparison.html', context)

@login_required
def price_tracker_view(request):
    user_id = str(request.user.id)
    user_estimates = db_manager.find('estimates', query={'user_id': user_id})
    trackers = db_manager.find('price_tracker', query={'user_id': user_id})

    if request.method == 'POST':
        est_id = request.POST.get('estimate_id')
        target_price = float(request.POST.get('target_price', 0))

        est = db_manager.find_one('estimates', {'_id': est_id})
        if est:
            current_est = est.get('estimated_price', 0)
            is_alert = current_est >= target_price

            db_manager.insert_one('price_tracker', {
                'user_id': user_id,
                'estimate_id': est_id,
                'product_title': f"{est.get('brand')} {est.get('model')}",
                'current_estimate': current_est,
                'target_price': target_price,
                'is_alert_active': is_alert,
                'created_at': datetime.utcnow().isoformat()
            })
            messages.success(request, "Price tracker created successfully!")
            return redirect('price_tracker')

    # Format trackers
    for tr in trackers:
        tr['current_fmt'] = CurrencyService.format_inr(tr.get('current_estimate'))
        tr['target_fmt'] = CurrencyService.format_inr(tr.get('target_price'))

    context = {
        'user_estimates': user_estimates,
        'trackers': trackers
    }
    return render(request, 'price_tracker.html', context)

@login_required
def profile_view(request):
    """User Profile View."""
    user_id = str(request.user.id)
    estimates_count = len(db_manager.find('estimates', query={'user_id': user_id}))

    return render(request, 'profile.html', {
        'user_obj': request.user,
        'estimates_count': estimates_count
    })

@user_passes_test(lambda u: u.is_staff or u.is_superuser, login_url='/login/')
def admin_dashboard_view(request):
    users_count = User.objects.count()
    products_count = len(db_manager.find('products', limit=1000))
    estimates = db_manager.find('estimates', limit=1000)
    ai_records = db_manager.find('ai_analysis', limit=50)
    api_logs = db_manager.find('api_logs', limit=50, sort_key='request_timestamp', sort_dir=-1)

    mobile_count = sum(1 for e in estimates if e.get('category') == 'Mobile')
    laptop_count = sum(1 for e in estimates if e.get('category') == 'Laptop')
    furniture_count = sum(1 for e in estimates if e.get('category') == 'Furniture')

    total_val = sum(float(e.get('estimated_price', 0)) for e in estimates)
    avg_val = (total_val / len(estimates)) if estimates else 0

    context = {
        'users_count': users_count,
        'products_count': products_count,
        'total_estimates': len(estimates),
        'mobile_count': mobile_count,
        'laptop_count': laptop_count,
        'furniture_count': furniture_count,
        'avg_val_fmt': CurrencyService.format_inr(avg_val),
        'ai_records': ai_records,
        'api_logs': api_logs,
        'is_mongo_live': db_manager.is_connected(),
        'is_gemini_active': ai_service.is_configured,
        'is_ml_active': ml_predictor.model is not None
    }
    return render(request, 'admin_dashboard.html', context)
