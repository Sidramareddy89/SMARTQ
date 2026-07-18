from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    CustomTokenObtainPairView, RegisterView, UserProfileView,
    BusinessListView, BusinessDetailView, ServiceCreateView, ServiceDetailView,
    BookingCreateView, UserBookingsListView, UpdateBookingStatusView, ReviewCreateView
)

urlpatterns = [
    # Authentication & Accounts
    path('auth/register/', RegisterView.as_view(), name='api_register'),
    path('auth/login/', CustomTokenObtainPairView.as_view(), name='api_login'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/profile/', UserProfileView.as_view(), name='api_profile'),

    # Business Directory (Public)
    path('businesses/', BusinessListView.as_view(), name='api_business_list'),
    path('businesses/<int:id>/', BusinessDetailView.as_view(), name='api_business_detail'),

    # Service Catalog Management (Business Owners)
    path('services/', ServiceCreateView.as_view(), name='api_service_create'),
    path('services/<int:id>/', ServiceDetailView.as_view(), name='api_service_detail'),

    # Booking Engine
    path('bookings/', BookingCreateView.as_view(), name='api_booking_create'),
    path('bookings/my-bookings/', UserBookingsListView.as_view(), name='api_my_bookings'),
    path('bookings/update-status/<int:id>/', UpdateBookingStatusView.as_view(), name='api_update_booking_status'),

    # Reviews & Feedback
    path('reviews/', ReviewCreateView.as_view(), name='api_review_create'),
]
