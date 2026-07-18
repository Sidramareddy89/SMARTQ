from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, CustomerProfile, BusinessProfile, Service, Booking, Review

# Customizing User Admin representation
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'role', 'is_staff', 'is_active')
    list_filter = ('role', 'is_staff', 'is_active')
    fieldsets = UserAdmin.fieldsets + (
        (None, {'fields': ('role',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {'fields': ('role',)}),
    )

class BusinessProfileAdmin(admin.ModelAdmin):
    list_display = ('business_name', 'category', 'location', 'average_rating', 'total_bookings', 'is_verified')
    list_filter = ('category', 'is_verified')
    search_fields = ('business_name', 'location')

class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'queue_number', 'customer', 'business', 'service', 'booking_date', 'status')
    list_filter = ('status', 'booking_date')
    search_fields = ('customer__username', 'business__business_name')

# Registering models with the admin site
admin.site.register(User, CustomUserAdmin)
admin.site.register(CustomerProfile)
admin.site.register(BusinessProfile, BusinessProfileAdmin)
admin.site.register(Service)
admin.site.register(Booking, BookingAdmin)
admin.site.register(Review)
