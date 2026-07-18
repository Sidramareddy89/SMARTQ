"""
SmartQ Quick-Start Script
Run: .venv\Scripts\python.exe run_smartq.py
"""
import subprocess
import sys
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))
python = os.path.join('.venv', 'Scripts', 'python.exe')

print("=" * 60)
print("  SmartQ Django Server Quick-Start")
print("=" * 60)

# Step 1: makemigrations
print("\n[1/3] Creating migrations...")
r = subprocess.run([python, 'manage.py', 'makemigrations'], capture_output=True, text=True)
print(r.stdout)
if r.returncode != 0:
    print("ERROR:", r.stderr)
    sys.exit(1)

# Step 2: migrate
print("[2/3] Applying migrations...")
r = subprocess.run([python, 'manage.py', 'migrate'], capture_output=True, text=True)
print(r.stdout)
if r.returncode != 0:
    print("ERROR:", r.stderr)
    sys.exit(1)

# Step 3: Create admin + demo users
print("[3/3] Ensuring admin + demo users exist...")
r = subprocess.run([python, 'create_admin.py'], capture_output=True, text=True)
print(r.stdout or "(already exists)")
r = subprocess.run([python, 'create_demo_users.py'], capture_output=True, text=True)
print(r.stdout or "(already exists)")

print("\n" + "=" * 60)
print("  ✅ Starting Django dev server at http://127.0.0.1:8000")
print("  Login page: http://127.0.0.1:8000/login.html")
print("  Customer:   john@example.com  / test1234")
print("  Business:   provider@smartq.com / provider123")
print("  Admin:      nagareddyreddy78@gmail.com / vnsreddY@123")
print("=" * 60 + "\n")
subprocess.run([python, 'manage.py', 'runserver', '8000'])
