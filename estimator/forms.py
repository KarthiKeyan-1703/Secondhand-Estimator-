from django import forms
from django.contrib.auth.models import User
from estimator.validators import validate_product_image

CONDITION_CHOICES = [
    ('Excellent', 'Excellent (Like New, No Defects)'),
    ('Very Good', 'Very Good (Minor Usage Signs)'),
    ('Good', 'Good (Normal Wear & Tear)'),
    ('Fair', 'Fair (Visible Scratches/Dents)'),
    ('Poor', 'Poor (Major Damage/Functional Defect)')
]

USAGE_CHOICES = [
    ('Light', 'Light Usage (Occasional)'),
    ('Normal', 'Normal Daily Usage'),
    ('Heavy', 'Heavy / Rough Usage')
]

WARRANTY_CHOICES = [
    ('Yes', 'Yes - Active Warranty'),
    ('No', 'No - Out of Warranty'),
    ('Expired', 'Expired Recently')
]

class MobileEstimateForm(forms.Form):
    brand = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Samsung, Apple, OnePlus'}))
    model = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Galaxy S23, iPhone 14'}))
    storage = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 128 GB, 256 GB'}))
    ram = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 8 GB, 12 GB'}))
    year_of_purchase = forms.IntegerField(min_value=2010, max_value=2026, widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '2023'}))
    original_purchase_price = forms.FloatField(min_value=0, widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 70000'}))
    current_age = forms.FloatField(min_value=0, max_value=20, widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 1.5'}))
    condition = forms.ChoiceField(choices=CONDITION_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    battery_health = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 88% or Good'}))
    screen_condition = forms.CharField(max_length=200, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Flawless, Minor scratch'}))
    body_condition = forms.CharField(max_length=200, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Side dent, Clean back'}))
    warranty_availability = forms.ChoiceField(choices=WARRANTY_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    accessories = forms.CharField(max_length=200, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Original Box, Fast Charger'}))
    usage_level = forms.ChoiceField(choices=USAGE_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    location = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Mumbai, Delhi, Bangalore'}))
    additional_description = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Any extra details...'}))
    product_image = forms.FileField(required=False, validators=[validate_product_image], widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}))


class LaptopEstimateForm(forms.Form):
    brand = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Dell, HP, Apple, Lenovo'}))
    model = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Inspiron 15, MacBook Air'}))
    processor = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Core i5 12th Gen, M1, Ryzen 7'}))
    ram = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 16 GB DDR4'}))
    storage = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 512 GB NVMe SSD'}))
    gpu = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. RTX 3050, Integrated Graphics'}))
    screen_size = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 15.6 Inch FHD'}))
    year_of_purchase = forms.IntegerField(min_value=2010, max_value=2026, widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '2022'}))
    original_purchase_price = forms.FloatField(min_value=0, widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 65000'}))
    current_age = forms.FloatField(min_value=0, max_value=20, widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 2.0'}))
    condition = forms.ChoiceField(choices=CONDITION_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    battery_condition = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 3-4 hours backup'}))
    warranty = forms.ChoiceField(choices=WARRANTY_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    accessories = forms.CharField(max_length=200, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Charger, Laptop Sleeve, Mouse'}))
    usage_level = forms.ChoiceField(choices=USAGE_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    location = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Bangalore, Pune, Chennai'}))
    additional_description = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Any extra specs or flaws...'}))
    product_image = forms.FileField(required=False, validators=[validate_product_image], widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}))


class FurnitureEstimateForm(forms.Form):
    furniture_type = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Sofa, Dining Table, Bed, Wardrobe'}))
    brand = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. IKEA, Featherlite, Godrej or Custom'}))
    material = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Solid Teak Wood, Leatherette, Metal'}))
    dimensions = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 6ft x 3ft x 2.5ft'}))
    age = forms.FloatField(min_value=0, max_value=30, widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 3.0'}))
    original_purchase_price = forms.FloatField(min_value=0, widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 40000'}))
    condition = forms.ChoiceField(choices=CONDITION_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    usage_level = forms.ChoiceField(choices=USAGE_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    damage_details = forms.CharField(max_length=200, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Slight fabric fade, minor scratch on leg'}))
    location = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Hyderabad, Kolkata, Ahmedabad'}))
    additional_description = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Assembly details, cushion state...'}))
    product_image = forms.FileField(required=False, validators=[validate_product_image], widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}))


class RegistrationForm(forms.ModelForm):
    name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full Name'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email Address'}))
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'}))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm Password'}))

    class Meta:
        model = User
        fields = ['username', 'email']

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', 'Passwords do not match.')
        return cleaned_data


class LoginForm(forms.Form):
    username_or_email = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username or Email'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'}))


class PriceTrackerForm(forms.Form):
    target_price = forms.FloatField(min_value=0, widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Target Price (₹)'}))
