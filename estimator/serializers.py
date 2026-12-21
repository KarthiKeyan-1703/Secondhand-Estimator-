from rest_framework import serializers

class UserRegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=6)

class UserLoginSerializer(serializers.Serializer):
    username_or_email = serializers.CharField()
    password = serializers.CharField(write_only=True)

class ProductEstimateInputSerializer(serializers.Serializer):
    category = serializers.ChoiceField(choices=['Mobile', 'Laptop', 'Furniture'])
    product_details = serializers.DictField()
    # Image uploaded via request.FILES

class AIAnalyzeSerializer(serializers.Serializer):
    category = serializers.CharField()
    product_details = serializers.DictField()

class MarketSearchSerializer(serializers.Serializer):
    category = serializers.CharField()
    brand = serializers.CharField()
    model = serializers.CharField(required=False, default="")

class CompareProductsSerializer(serializers.Serializer):
    estimate_id_1 = serializers.CharField()
    estimate_id_2 = serializers.CharField()

class PriceTrackerInputSerializer(serializers.Serializer):
    estimate_id = serializers.CharField()
    target_price = serializers.FloatField(min_value=0)
