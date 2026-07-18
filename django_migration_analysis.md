# 📊 SmartQ: Django Migration & Full System Analysis

As a Senior Full-Stack Developer, here is a detailed breakdown of the complete **SmartQ** system: what technologies are used, the exact features of each frontend page, and how we engineered **100% backward compatibility** in the new Django backend to match the legacy Node.js/Express expectations.

---

## 🛠️ 1. Technical Stack Comparison

| Component | Legacy System (Node.js) | Migrated System (Django) |
| :--- | :--- | :--- |
| **Runtime / Engine** | Node.js (V8) | Python 3.x |
| **Web Server / Framework** | Express.js | Django 5.x + Django REST Framework (DRF) |
| **Database** | MongoDB (Mongoose ORM) | SQLite (Development) / PostgreSQL (Production) |
| **Real-time Event Engine** | *None (Pure HTTP Polling)* | **Django Channels + Daphne** (WebSocket server) |
| **Authentication** | Custom JWT Token Auth | DRF SimpleJWT Token Authentication |
| **Frontend Serving** | Express Static Middleware | Django Template & Static Views |

---

## 🎨 2. Frontend Layout & Features Analysis

The frontend consists of **9 Vanilla HTML/CSS/JS pages** located in `floral/USSR.html/`. Here is the purpose and user flow of each page:

### 1. Main Landing Page (`index.html`)
- **Features:** A modern welcome landing page showing features, hero section, and navigation buttons.
- **Role:** Directs users to Register (as Customer or Business) or Log In.

### 2. Universal Login Page (`login.html`)
- **Features:** Single login form. JavaScript checks the returned user profile role to decide where to redirect.
- **Backend Calls:** Calls `/api/customer/login` or `/api/business/login` sending `{ email, password }`.
- **Flow:** If role is `customer`, it redirects to `uoiftlexia_comms.html`. If `business`, it redirects to `opdex.ordinates.html`.

### 3. Customer Registration (`phonex.html`)
- **Features:** Fields for `firstName`, `lastName`, `email`, `phone`, `accountType`, `password`.
- **Backend Calls:** Calls `POST /api/customer/register`.

### 4. Service Provider Registration (`iiradian.html`)
- **Features:** Fields for `fullName`, `businessName`, `email`, `phone`, `category` (Salon, Hospital, Government, etc.), `operatingHours`, `location`, `bio`, `password`.
- **Backend Calls:** Calls `POST /api/business/register`.

### 5. Customer Dashboard (`uoiftlexia_comms.html`)
- **Features:** 
  - Dynamic category selector (Government Services, Hospital Services, Salon, Cyber Centres, Ironing, etc.).
  - Search bar to search providers by name, category, or location.
  - Interactive calendar/time-slot selector to book a queue ticket.
  - Live Queue Card: Displays the user's active bookings, token queue position, and estimated wait time.
- **Backend Calls:** Calls `/api/business/all` (to load providers), `/api/booking/my-bookings`, and `POST /api/booking/create`.

### 6. Control Room (`genolax.html`)
- **Features:** Older/secondary dashboard showing charts, visitor profiles, and status reports.

### 7. Business Dashboards (`opdex.ordinates.html` / `uftopia_.html`)
- **Features:**
  - Real-time queue monitor showing pending, active, and completed appointments.
  - Action buttons: "Call Next Patient/Customer", "Complete Appointment", "Cancel Appointment".
  - Business analytics cards (Total bookings, revenue, ratings, peak hours).
  - Business profile settings editor.
- **Backend Calls:** Calls `/api/booking/business/<id>`, `/api/booking/update-status/<id>`, `/api/business/analytics`, and `PUT /api/business/profile`.

---

## ⚙️ 3. How the Back-to-Back Backend Compatibility Works

To avoid changing thousands of lines of frontend JavaScript, the new Django backend supports **dual-style endpoints**:

### A. Authentication Mapping
- When the frontend calls `/api/customer/login` or `/api/business/login`, Django processes it through a customized SimpleJWT serializer that parses `email` instead of `username`, authenticates the user, and returns the exact JSON keys expected (e.g. `{ success: true, token: "...", customer: { ... } }`).

### B. Business Catalog Mapping
- The `/api/business/all` endpoint serves the list of all registered business profiles, automatically mapping categories to human-friendly terms (e.g. `HEALTH` ➔ `Health & Wellness`) and appending the service lists.

### C. Booking & Queue Engine
- The `/api/booking/create` endpoint maps a request from the customer. The backend auto-calculates the next queue token number for that business on that day, and computes the estimated wait time using the active queue length.

---

## ⚡ 4. Real-Time Engine (WebSockets)

1. **WS Handshake:** When the dashboards load, the client opens a WebSocket connection to `ws://localhost:8000/ws/queue/<business_profile_id>/?token=<jwt_token>`.
2. **Security:** `JWTAuthMiddleware` extracts the token from the query parameters, decodes it, and links the user object to the WebSocket connection.
3. **Instant Broadcasting:** When a business calls a customer or changes a booking status (via `/api/booking/update-status/<id>`), Django triggers a channel group message. The active customer dashboards receive the update instantly and refresh their UI without requiring page reloads!
