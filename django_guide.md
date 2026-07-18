# 🚀 SmartQ: Django Backend Guide (Beginner-Friendly)

Welcome to the new Django backend for **SmartQ**! This system has been designed from scratch to support all types of local, digital, and government services with real-time updates.

---

## 📂 Project Structure

Your new Django backend is organized directly in your workspace root directory:
```
freeto use 3 - Copy/          # Workspace root directory
├── manage.py                 # CLI tool to run server, migrate database, etc.
├── .env                      # Environment secrets (keeps database keys secure)
├── .gitignore                # File to exclude caches, database files, etc.
├── db.sqlite3                # Local development database
│
├── smartq_backend/           # Django settings configuration folder
│   ├── settings.py           # Core settings (configured for JWT, Channels, Database)
│   ├── urls.py               # Global URLs (points to admin, API, and frontend HTML views)
│   ├── asgi.py               # ASGI config (handles HTTP + WebSockets)
│   └── wsgi.py               # WSGI config (production HTTP)
│
├── api/                      # Main business logic app folder
│   ├── admin.py              # Custom admin panel interface configurations
│   ├── models.py             # Database Tables (User, Customer, Business, Service, Booking, Review)
│   ├── serializers.py        # Converts DB rows to JSON for REST APIs
│   ├── views.py              # REST API controllers & real-time broadcasts
│   ├── urls.py               # API endpoint paths
│   ├── middleware.py         # Custom JWT reader for WebSockets
│   ├── consumers.py          # WebSocket connection handler
│   └── routing.py            # WebSocket paths
│
└── floral/                   # Frontend directory
    └── USSR.html/            # Contains all 9 original HTML files (served directly!)
```

---

## 🗄️ City-Level Services Schema (`api/models.py`)

The database is built specifically to support your service ecosystem. Here are the core tables:

### 1. Custom User (`User`)
Extends Django's authentication system. Has a `role` field:
- **`CUSTOMER`**: Regular citizen looking to book services.
- **`BUSINESS`**: Local service provider (e.g. Salon owner, Clinic coordinator, Government desk administrator).

### 2. Business Profile (`BusinessProfile`)
Connected to a Business User. Contains:
- `business_name`, `phone`, `operating_hours`, `location`, `bio`.
- **`category`**: Supports all target city-level services:
  - `GOVERNMENT`: Aadhaar, PAN card, registration desks, etc.
  - `DIGITAL`: Local cyber/digital shops, scanning, printing.
  - `HOSPITAL`: Clinics, diagnostics, health appointment queues.
  - `SALON`: Hair cutting, spa, wellness.
  - `CYBER_CENTRE`: Computer timing rent slots.
  - `IRONING`: Laundry drop-off & iron pressing waitlist.
  - `OTHER`: Electrician, plumbing, custom services.
- **Real-Time Analytics:** Auto-tracks `total_bookings`, `total_revenue`, `profile_views`, and `average_rating`.

### 3. Service Catalog (`Service`)
Individual offerings linked to a business.
- *Examples:* "Aadhaar Name Correction" (₹50, 20m), "Hair Cut & Styling" (₹200, 30m), "Shirt Ironing" (₹10, 5m).

### 4. Booking Queue (`Booking`)
Handles reservations and real-time waitlists.
- **Automated Queueing:** The save method automatically assigns a daily `queue_number` (starting at 1 each morning) and calculates `estimated_wait_time` based on pending bookings in front.
- **Status workflow:** `pending` ➔ `confirmed` ➔ `completed` or `cancelled`.

---

## ⚡ Real-Time WebSocket Architecture

We set up **Django Channels** for live queue updates. Here is how it functions under the hood:

1. **Client Connects:** The browser connects to `ws://localhost:8000/ws/queue/<business_id>/?token=<jwt_token>`.
2. **Authentication:** The `JWTAuthMiddleware` reads the token, verifies it, and logs in the connection.
3. **Subscriptions:** The connection joins a channel group: `business_<business_id>`.
4. **Events:** When a booking is created or updated in `views.py`, it broadcasts an event.
5. **Updates:** All connected clients immediately receive `{"event": "queue_update"}` and update their screens without reloading the page!

---

## 🛠️ Step-by-Step: How to Run the Backend (For Beginners)

Open your command prompt or terminal in the project folder and run the following:

### 1. Setup Virtual Environment & Install Packages
```bash
# 1. Navigate to your workspace directory
cd "d:\smartq\4-PBL-PROJECT\freeto use 3 - Copy"

# 2. Create a virtual environment
python -m venv venv

# 3. Activate the environment
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# 4. Install the required libraries
pip install django djangorestframework django-cors-headers channels channels_redis daphne psycopg2-binary python-decouple djangorestframework-simplejwt
```

### 2. Run Database Migrations
```bash
# Prepare the database schema files
python manage.py makemigrations api

# Apply schemas to the database (creates db.sqlite3 automatically)
python manage.py migrate
```

### 3. Create an Admin Superuser
```bash
# Create an account to log in to http://localhost:8000/admin/
python manage.py createsuperuser
```
*Follow the terminal prompts to choose a username, email, and password.*

### 4. Start the Server!
```bash
python manage.py runserver
```

---

## 🔗 Live Testing
- **Django Admin Portal:** Visit [http://localhost:8000/admin/](http://localhost:8000/admin/) to view, add, or delete bookings, businesses, and users.
- **API Documentation Root:** Visit [http://localhost:8000/api/](http://localhost:8000/api/) to test auth endpoints.
- **Frontend Pages:** Django is configured to serve your frontend files! Visit [http://localhost:8000/](http://localhost:8000/) to access the main landing page directly from Django.
