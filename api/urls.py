from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    CustomTokenObtainPairView, RegisterView, AuthMeView, UserProfileView,
    CustomerProfileUpdateView,
    BusinessListView, BusinessDetailView, ServiceCreateView, ServiceDetailView,
    BookingCreateView, UserBookingsListView, UpdateBookingStatusView, ReviewCreateView,

    # Legacy Compatibility Views
    CustomerRegisterView, BusinessRegisterView, LegacyBusinessListView,
    LegacyBookingCreateView, LegacyMyBookingsView, LegacyBusinessBookingsView,
    LegacyUpdateBookingStatusView, LegacyBusinessProfileUpdateView, LegacyBusinessAnalyticsView,
    VerifyBusinessView, AdminAnalyticsView,
    
    # Phase 4 ViewSets
    ServiceCategoryViewSet, ServiceCenterViewSet, ServiceTypeViewSet,
    SlotBookingViewSet, ProviderBookingViewSet, ProviderSlotViewSet,
    AdminGovOverviewView
)

router = DefaultRouter()
router.register(r'categories', ServiceCategoryViewSet, basename='categories')
router.register(r'centers', ServiceCenterViewSet, basename='centers')
router.register(r'services', ServiceTypeViewSet, basename='services')
router.register(r'bookings', SlotBookingViewSet, basename='bookings')
router.register(r'provider/bookings', ProviderBookingViewSet, basename='provider_bookings')
router.register(r'provider/slots', ProviderSlotViewSet, basename='provider_slots')

urlpatterns = [
    # ── Phase 4 DRF Endpoints ─────────────────────────────────────
    path('', include(router.urls)),
    path('admin/overview/', AdminGovOverviewView.as_view(), name='api_admin_overview'),

    # ── Auth Endpoints (Phase 2 deliverables) ──────────────────────
    path('auth/register/', RegisterView.as_view(), name='api_register'),
    path('auth/login/', CustomTokenObtainPairView.as_view(), name='api_login'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='api_token_refresh'),
    path('auth/me/', AuthMeView.as_view(), name='api_auth_me'),
    path('auth/profile/', UserProfileView.as_view(), name='api_profile'),

    # ── Modern REST API Endpoints ──────────────────────────────────
    path('businesses/', BusinessListView.as_view(), name='api_business_list'),
    path('businesses/<int:id>/', BusinessDetailView.as_view(), name='api_business_detail'),
    path('customer/profile/', CustomerProfileUpdateView.as_view(), name='api_customer_profile_patch'),
    path('services-legacy/', ServiceCreateView.as_view(), name='api_service_create'),
    path('services-legacy/<int:id>/', ServiceDetailView.as_view(), name='api_service_detail'),
    path('bookings-legacy/', BookingCreateView.as_view(), name='api_booking_create'),
    path('bookings-legacy/my-bookings/', UserBookingsListView.as_view(), name='api_my_bookings'),
    path('bookings-legacy/update-status/<int:id>/', UpdateBookingStatusView.as_view(), name='api_update_booking_status'),
    path('reviews/', ReviewCreateView.as_view(), name='api_review_create'),

    # ── Legacy Express.js compatibility endpoints ──────────────────
    path('customer/register', CustomerRegisterView.as_view(), name='legacy_customer_register'),
    path('customer/login', CustomTokenObtainPairView.as_view(), name='legacy_customer_login'),
    path('customer/profile', UserProfileView.as_view(), name='legacy_customer_profile'),

    path('business/register', BusinessRegisterView.as_view(), name='legacy_business_register'),
    path('business/login', CustomTokenObtainPairView.as_view(), name='legacy_business_login'),
    path('business/profile', LegacyBusinessProfileUpdateView.as_view(), name='legacy_business_profile_update'),
    path('business/all', LegacyBusinessListView.as_view(), name='legacy_business_all'),
    path('business/analytics', LegacyBusinessAnalyticsView.as_view(), name='legacy_business_analytics'),

    path('booking/create', LegacyBookingCreateView.as_view(), name='legacy_booking_create'),
    path('booking/my-bookings', LegacyMyBookingsView.as_view(), name='legacy_booking_my_bookings'),
    path('bookings/my-bookings/', LegacyMyBookingsView.as_view(), name='legacy_bookings_my_bookings_plural'),
    path('booking/business/<int:business_id>', LegacyBusinessBookingsView.as_view(), name='legacy_business_bookings'),
    path('booking/update-status/<int:id>', LegacyUpdateBookingStatusView.as_view(), name='legacy_update_booking_status'),
    path('bookings/update-status/<int:id>/', LegacyUpdateBookingStatusView.as_view(), name='legacy_update_booking_status_plural'),

    # Admin endpoints
    path('admin/verify-business/<int:id>', VerifyBusinessView.as_view(), name='api_admin_verify_business'),
    path('admin/analytics', AdminAnalyticsView.as_view(), name='api_admin_analytics'),
]
