from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    User, CustomerProfile, ProviderProfile, ServiceCenter,
    BusinessProfile, Service, Booking, Review,
    ServiceCategory, ServiceType, Slot, SlotBooking
)


class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'role', 'is_staff', 'is_active')
    list_filter = ('role', 'is_staff', 'is_active')
    fieldsets = UserAdmin.fieldsets + (
        ('SmartQ Role', {'fields': ('role',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('SmartQ Role', {'fields': ('role',)}),
    )


class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'phone_number', 'address', 'account_type', 'created_at')
    search_fields = ('user__username', 'user__email', 'phone')


class ProviderProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'staff_id', 'service_center', 'created_at')
    list_filter = ('service_center',)
    search_fields = ('user__username', 'staff_id')


class ServiceCenterAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'phone', 'opening_time', 'closing_time', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('name', 'address', 'phone')


class BusinessProfileAdmin(admin.ModelAdmin):
    list_display = ('business_name', 'category', 'location', 'average_rating', 'total_bookings', 'is_verified')
    list_filter = ('category', 'is_verified')
    search_fields = ('business_name', 'location')


class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'queue_number', 'customer', 'business', 'service', 'booking_date', 'status')
    list_filter = ('status', 'booking_date')
    search_fields = ('customer__username', 'business__business_name')



class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'slug')


class ServiceTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'center', 'duration_minutes', 'fee', 'requires_documents', 'processing_days')
    list_filter = ('center', 'requires_documents')
    search_fields = ('name', 'center__name')


class SlotAdmin(admin.ModelAdmin):
    list_display = ('id', 'service_type', 'center', 'date', 'start_time', 'end_time', 'capacity', 'booked_count', 'status')
    list_filter = ('date', 'status', 'center')
    search_fields = ('service_type__name', 'center__name')


class SlotBookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'token_number', 'customer', 'slot', 'status', 'payment_status', 'created_at')
    list_filter = ('status', 'payment_status', 'created_at')
    search_fields = ('customer__username', 'slot__service_type__name', 'slot__center__name')


admin.site.register(User, CustomUserAdmin)
admin.site.register(CustomerProfile, CustomerProfileAdmin)
admin.site.register(ProviderProfile, ProviderProfileAdmin)
admin.site.register(ServiceCenter, ServiceCenterAdmin)
admin.site.register(BusinessProfile, BusinessProfileAdmin)
admin.site.register(Service)
admin.site.register(Booking, BookingAdmin)
admin.site.register(Review)

admin.site.register(ServiceCategory, ServiceCategoryAdmin)
admin.site.register(ServiceType, ServiceTypeAdmin)
admin.site.register(Slot, SlotAdmin)
admin.site.register(SlotBooking, SlotBookingAdmin)

