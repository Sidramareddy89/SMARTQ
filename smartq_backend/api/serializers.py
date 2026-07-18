from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import CustomerProfile, BusinessProfile, Service, Booking, Review

User = get_user_model()

# ----------------------------------------------------
# 1. USER SERIALIZER (Supports registration & profile info)
# ----------------------------------------------------
class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'password', 'role', 'first_name', 'last_name')

    def create(self, validated_data):
        """Creates a User and hashes the password properly."""
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            role=validated_data.get('role', User.Roles.CUSTOMER),
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', '')
        )
        
        # Auto-create empty profiles depending on the role
        if user.role == User.Roles.CUSTOMER:
            CustomerProfile.objects.create(user=user)
        elif user.role == User.Roles.BUSINESS:
            # We create with defaults; details are filled in during profile setup
            BusinessProfile.objects.create(
                user=user,
                business_name=f"{user.username}'s Business",
                phone="0000000000",
                location="TBD"
            )
        return user


# ----------------------------------------------------
# 2. CUSTOMER PROFILE SERIALIZER
# ----------------------------------------------------
class CustomerProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True)

    class Meta:
        model = CustomerProfile
        fields = ('id', 'username', 'email', 'phone', 'account_type', 'newsletter_opt', 'created_at')


# ----------------------------------------------------
# 3. SERVICE SERIALIZER
# ----------------------------------------------------
class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ('id', 'business', 'name', 'price', 'duration', 'description', 'created_at')
        read_only_fields = ('business',)


# ----------------------------------------------------
# 4. BUSINESS PROFILE SERIALIZER (Includes services list)
# ----------------------------------------------------
class BusinessProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True)
    services = ServiceSerializer(many=True, read_only=True)
    category_display = serializers.CharField(source='get_category_display', read_only=True)

    class Meta:
        model = BusinessProfile
        fields = (
            'id', 'username', 'email', 'business_name', 'category', 'category_display',
            'phone', 'year_established', 'operating_hours', 'location', 'bio',
            'is_verified', 'profile_views', 'total_bookings', 'total_revenue',
            'average_rating', 'services', 'created_at'
        )
        read_only_fields = ('is_verified', 'profile_views', 'total_bookings', 'total_revenue', 'average_rating')


# ----------------------------------------------------
# 5. BOOKING SERIALIZER (With details for list views)
# ----------------------------------------------------
class BookingSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.username', read_only=True)
    business_name = serializers.CharField(source='business.business_name', read_only=True)
    service_name = serializers.CharField(source='service.name', read_only=True)
    service_price = serializers.DecimalField(source='service.price', max_digits=8, decimal_places=2, read_only=True)

    class Meta:
        model = Booking
        fields = (
            'id', 'customer', 'customer_name', 'business', 'business_name',
            'service', 'service_name', 'service_price', 'booking_date',
            'time_slot', 'status', 'notes', 'queue_number', 'estimated_wait_time',
            'created_at', 'updated_at'
        )
        read_only_fields = ('customer', 'queue_number', 'estimated_wait_time')


# ----------------------------------------------------
# 6. REVIEW SERIALIZER
# ----------------------------------------------------
class ReviewSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.username', read_only=True)

    class Meta:
        model = Review
        fields = ('id', 'booking', 'customer', 'customer_name', 'business', 'rating', 'comment', 'created_at')
        read_only_fields = ('customer', 'business')
