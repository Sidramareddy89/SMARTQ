"""
Run this once to create the SmartQ admin account.
Usage: python create_admin.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartq_backend.settings')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

username = 'admin'
email = 'nagareddyreddy78@gmail.com'
password = 'vnsreddY@123'

if User.objects.filter(username=username).exists():
    print(f"Admin '{username}' already exists. Updating password...")
    user = User.objects.get(username=username)
    user.set_password(password)
    user.is_staff = True
    user.is_superuser = True
    user.role = 'ADMIN'
    user.save()
    print("Password updated successfully!")
else:
    user = User.objects.create_superuser(
        username=username,
        email=email,
        password=password,
    )
    user.role = 'ADMIN'
    user.save()
    print(f"\n✅ Admin created successfully!")
    print(f"   Username : {username}")
    print(f"   Email    : {email}")
    print(f"   Password : {password}")
    print(f"\n   Login at : http://127.0.0.1:8000/admin/")
