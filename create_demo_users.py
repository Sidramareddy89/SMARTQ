"""
Run this once to create the SmartQ Demo accounts for Customer and Service Provider.
Usage: python create_demo_users.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartq_backend.settings')
django.setup()

from django.contrib.auth import get_user_model
from api.models import CustomerProfile, BusinessProfile

User = get_user_model()

# 1. Create Demo Customer
customer_email = 'john@example.com'
customer_pass = 'test1234'
if not User.objects.filter(email=customer_email).exists():
    user = User.objects.create_user(
        username='demo_customer',
        email=customer_email,
        password=customer_pass,
        first_name='John',
        last_name='Doe',
        role=User.Roles.CUSTOMER
    )
    # Ensure profile is created (or it should be auto-created by signals in some apps, but let's be safe)
    CustomerProfile.objects.get_or_create(user=user, defaults={'phone': '9876543210'})
    print(f"✅ Demo Customer created: {customer_email} / {customer_pass}")
else:
    print(f"ℹ️ Demo Customer already exists: {customer_email}")

# 2. Create Demo Service Provider (Business Profile)
provider_email = 'provider@smartq.com'
provider_pass = 'provider123'
if not User.objects.filter(email=provider_email).exists():
    user = User.objects.create_user(
        username='demo_provider',
        email=provider_email,
        password=provider_pass,
        first_name='Jane',
        last_name='Smith',
        role=User.Roles.BUSINESS
    )
    BusinessProfile.objects.get_or_create(
        user=user,
        defaults={
            'business_name': 'SmartQ Demo Clinic',
            'phone': '1122334455',
            'category': 'HOSPITAL',
            'location': 'Downtown Medical Center',
            'operating_hours': '9 AM - 6 PM'
        }
    )
    print(f"✅ Demo Service Provider created: {provider_email} / {provider_pass}")
else:
    print(f"ℹ️ Demo Service Provider already exists: {provider_email}")

print("\n🎉 Demo accounts are ready! You can now use the Auto-Sign In buttons.")
