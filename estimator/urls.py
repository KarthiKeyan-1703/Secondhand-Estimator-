from django.urls import path
from estimator import views, api_views

urlpatterns = [
    # Web views
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('estimate/', views.estimate_product, name='estimate'),
    path('result/<str:estimate_id>/', views.result_view, name='result'),
    path('ai-result/<str:product_id>/', views.ai_result_view, name='ai_result'),
    path('market-comparison/<str:estimate_id>/', views.market_comparison_view, name='market_comparison'),
    path('history/', views.estimate_history, name='history'),
    path('history/<str:estimate_id>/', views.history_detail, name='history_detail'),
    path('history/delete/<str:estimate_id>/', views.delete_history, name='delete_history'),
    path('compare/', views.compare_products_view, name='compare'),
    path('price-tracker/', views.price_tracker_view, name='price_tracker'),
    path('profile/', views.profile_view, name='profile'),
    path('custom-admin/', views.admin_dashboard_view, name='admin_dashboard'),

    # REST API
    path('api/register/', api_views.APIRegisterView.as_view(), name='api_register'),
    path('api/login/', api_views.APILoginView.as_view(), name='api_login'),
    path('api/estimate/', api_views.APIEstimateView.as_view(), name='api_estimate'),
    path('api/ai-analyze/', api_views.APIAIAnalyzeView.as_view(), name='api_ai_analyze'),
    path('api/market-search/', api_views.APIMarketSearchView.as_view(), name='api_market_search'),
    path('api/estimate/<str:id>/', api_views.APIEstimateDetailView.as_view(), name='api_estimate_detail'),
    path('api/history/', api_views.APIHistoryView.as_view(), name='api_history'),
    path('api/history/<str:id>/', api_views.APIHistoryView.as_view(), name='api_history_delete'),
    path('api/compare/', api_views.APICompareView.as_view(), name='api_compare'),
    path('api/dashboard/', api_views.APIDashboardView.as_view(), name='api_dashboard'),
    path('api/market-data/', api_views.APIMarketDataView.as_view(), name='api_market_data'),
    path('api/track-product/', api_views.APITrackProductView.as_view(), name='api_track_product'),
    path('api/profile/', api_views.APIProfileView.as_view(), name='api_profile'),
]
