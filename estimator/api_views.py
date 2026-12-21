from datetime import datetime
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login as auth_login

from estimator.db import db_manager
from estimator.serializers import (
    UserRegisterSerializer, UserLoginSerializer, ProductEstimateInputSerializer,
    AIAnalyzeSerializer, MarketSearchSerializer, CompareProductsSerializer,
    PriceTrackerInputSerializer
)
from estimator.services.ai_service import ai_service
from estimator.services.market_service import market_service
from estimator.services.estimator import estimator_service
from ml.predict import ml_predictor

class APIRegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        if User.objects.filter(username=data['username']).exists():
            return Response({'error': 'Username already exists.'}, status=status.HTTP_400_BAD_REQUEST)
        if User.objects.filter(email=data['email']).exists():
            return Response({'error': 'Email already registered.'}, status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.create_user(
            username=data['username'],
            email=data['email'],
            password=data['password'],
            first_name=data['name']
        )
        db_manager.insert_one('users', {
            'django_user_id': user.id,
            'username': user.username,
            'email': user.email,
            'name': data['name'],
            'created_at': datetime.utcnow().isoformat()
        })

        return Response({'message': 'Registration successful.', 'user_id': user.id}, status=status.HTTP_201_CREATED)

class APILoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        val = serializer.validated_data['username_or_email']
        password = serializer.validated_data['password']

        username = val
        if '@' in val:
            u_obj = User.objects.filter(email=val).first()
            if u_obj:
                username = u_obj.username

        user = authenticate(request, username=username, password=password)
        if user:
            auth_login(request, user)
            return Response({'message': 'Login successful.', 'username': user.username, 'id': user.id}, status=status.HTTP_200_OK)
        return Response({'error': 'Invalid credentials.'}, status=status.HTTP_401_UNAUTHORIZED)

class APIEstimateView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = ProductEstimateInputSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        category = serializer.validated_data['category']
        product_details = serializer.validated_data['product_details']

        brand = product_details.get('brand', 'Generic')
        model = product_details.get('model', product_details.get('furniture_type', 'Generic'))
        user_id = str(request.user.id) if request.user.is_authenticated else "anonymous"

        product_doc = db_manager.insert_one('products', {
            'user_id': user_id,
            'category': category,
            'product_details': product_details,
            'created_at': datetime.utcnow().isoformat()
        })
        product_id = product_doc['_id']

        ai_res = ai_service.analyze_product(category, product_details)
        db_manager.insert_one('ai_analysis', {
            'product_id': product_id,
            'detected_category': ai_res['category'],
            'condition_score': ai_res['condition_score'],
            'confidence': ai_res['confidence'],
            'ai_reason': ai_res['reason'],
            'created_at': datetime.utcnow().isoformat()
        })

        market_listings, market_summary = market_service.get_market_analysis(category, brand, model)

        ml_pred = ml_predictor.predict_price({
            'category': category,
            'brand': brand,
            'age': product_details.get('current_age', product_details.get('age', 1.5)),
            'original_price': product_details.get('original_purchase_price', 30000),
            'condition_score': ai_res.get('condition_score', 75),
            'warranty': product_details.get('warranty_availability', product_details.get('warranty', 'No')),
            'usage': product_details.get('usage_level', 'Normal'),
            'market_median': market_summary.get('median_price', 20000)
        })

        est_res = estimator_service.calculate_estimate(product_details, ai_res, market_summary, ml_pred)

        estimate_doc = db_manager.insert_one('estimates', {
            'user_id': user_id,
            'product_id': product_id,
            'category': category,
            'brand': brand,
            'model': model,
            'base_market_price': est_res['base_market_price'],
            'estimated_price': est_res['estimated_price'],
            'quick_sale_price': est_res['quick_sale_price'],
            'recommended_listing_price': est_res['recommended_listing_price'],
            'confidence_score': est_res['confidence_score'],
            'explanation': est_res['explanation'],
            'created_at': datetime.utcnow().isoformat()
        })

        return Response({
            'estimate_id': estimate_doc['_id'],
            'ai_analysis': ai_res,
            'market_summary': market_summary,
            'estimate': est_res
        }, status=status.HTTP_201_CREATED)

class APIAIAnalyzeView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = AIAnalyzeSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        category = serializer.validated_data['category']
        product_details = serializer.validated_data['product_details']
        ai_res = ai_service.analyze_product(category, product_details)
        return Response(ai_res, status=status.HTTP_200_OK)

class APIMarketSearchView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = MarketSearchSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        category = serializer.validated_data['category']
        brand = serializer.validated_data['brand']
        model = serializer.validated_data['model']

        listings, summary = market_service.get_market_analysis(category, brand, model)
        return Response({'summary': summary, 'listings': listings}, status=status.HTTP_200_OK)

class APIEstimateDetailView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, id):
        estimate = db_manager.find_one('estimates', {'_id': id})
        if not estimate:
            return Response({'error': 'Estimate not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(estimate, status=status.HTTP_200_OK)

class APIHistoryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user_id = str(request.user.id)
        history = db_manager.find('estimates', query={'user_id': user_id}, sort_key='created_at', sort_dir=-1)
        return Response({'history': history}, status=status.HTTP_200_OK)

    def delete(self, request, id):
        user_id = str(request.user.id)
        deleted = db_manager.delete_one('estimates', {'_id': id, 'user_id': user_id})
        if deleted:
            return Response({'message': 'History item deleted.'}, status=status.HTTP_200_OK)
        return Response({'error': 'Item not found.'}, status=status.HTTP_404_NOT_FOUND)

class APICompareView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = CompareProductsSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        id1 = serializer.validated_data['estimate_id_1']
        id2 = serializer.validated_data['estimate_id_2']

        est1 = db_manager.find_one('estimates', {'_id': id1})
        est2 = db_manager.find_one('estimates', {'_id': id2})

        if not est1 or not est2:
            return Response({'error': 'One or both estimates not found.'}, status=status.HTTP_404_NOT_FOUND)

        return Response({
            'product_1': est1,
            'product_2': est2,
            'winner': 'product_1' if est1.get('estimated_price', 0) >= est2.get('estimated_price', 0) else 'product_2'
        }, status=status.HTTP_200_OK)

class APIDashboardView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user_id = str(request.user.id)
        estimates = db_manager.find('estimates', query={'user_id': user_id}, limit=5)
        total = len(estimates)
        return Response({'total_estimates': total, 'recent_estimates': estimates}, status=status.HTTP_200_OK)

class APIMarketDataView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        category = request.GET.get('category', 'Mobile')
        brand = request.GET.get('brand', 'Samsung')
        model = request.GET.get('model', 'Galaxy')

        listings, summary = market_service.get_market_analysis(category, brand, model)
        return Response({'summary': summary, 'listings': listings}, status=status.HTTP_200_OK)

class APITrackProductView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = PriceTrackerInputSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        est_id = serializer.validated_data['estimate_id']
        target_price = serializer.validated_data['target_price']
        user_id = str(request.user.id)

        est = db_manager.find_one('estimates', {'_id': est_id})
        if not est:
            return Response({'error': 'Estimate not found.'}, status=status.HTTP_404_NOT_FOUND)

        tracker = db_manager.insert_one('price_tracker', {
            'user_id': user_id,
            'estimate_id': est_id,
            'product_title': f"{est.get('brand')} {est.get('model')}",
            'current_estimate': est.get('estimated_price'),
            'target_price': target_price,
            'created_at': datetime.utcnow().isoformat()
        })
        return Response({'message': 'Tracker created.', 'tracker': tracker}, status=status.HTTP_201_CREATED)

class APIProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response({
            'username': user.username,
            'email': user.email,
            'name': user.first_name
        }, status=status.HTTP_200_OK)
