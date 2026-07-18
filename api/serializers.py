from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import CustomerProfile, ProviderProfile, ServiceCenter, BusinessProfile, Service, Booking, Review

User = get_user_model()


# ====================================================
# AUTH SERIALIZERS
# ====================================================

# ----------------------------------------------------
# 1. REGISTER SERIALIZER — handles all 3 roles
# ----------------------------------------------------
class RegisterSerializer(serializers.ModelSerializer):
    """
    Accepts: username, email, password, role, first_name, last_name
    Plus optional profile fields nested under the request body:
      - Customer: phone_number, address, account_type
      - Provider: staff_id, service_center (id)
      - Business: business_name, phone, category, location, operating_hours, bio
    """
    password = serializers.CharField(write_only=True, min_length=6)

    # Optional profile fields (not on the User model, used in create())
    phone_number = serializers.CharField(required=False, write_only=True)
    address = serializers.CharField(required=False, write_only=True)
    account_type = serializers.CharField(required=False, write_only=True)
    staff_id = serializers.CharField(required=False, write_only=True)
    service_center = serializers.IntegerField(required=False, write_only=True)
    business_name = serializers.CharField(required=False, write_only=True)
    phone = serializers.CharField(required=False, write_only=True)
    category = serializers.CharField(required=False, write_only=True)
    location = serializers.CharField(required=False, write_only=True)
    operating_hours = serializers.CharField(required=False, write_only=True)
    bio = serializers.CharField(required=False, write_only=True)

    class Meta:
        model = User
        fields = (
            'id', 'username', 'email', 'password', 'role',
            'first_name', 'last_name',
            # profile write-only extras
            'phone_number', 'address', 'account_type',
            'staff_id', 'service_center',
            'business_name', 'phone', 'category', 'location',
            'operating_hours', 'bio',
        )
        extra_kwargs = {
            'role': {'required': True},
        }

    def validate_role(self, value):
        valid = [c[0] for c in User.Roles.choices]
        if value not in valid:
            raise serializers.ValidationError(
                f"Invalid role '{value}'. Must be one of: {', '.join(valid)}"
            )
        return value

    def create(self, validated_data):
        # Pop profile-specific fields before creating the User
        phone_number = validated_data.pop('phone_number', '')
        address = validated_data.pop('address', '')
        account_type = validated_data.pop('account_type', 'standard')
        staff_id = validated_data.pop('staff_id', None)
        service_center_id = validated_data.pop('service_center', None)
        business_name = validated_data.pop('business_name', '')
        phone = validated_data.pop('phone', '')
        category = validated_data.pop('category', 'OTHER')
        location = validated_data.pop('location', '')
        operating_hours = validated_data.pop('operating_hours', '09:00 AM - 08:00 PM')
        bio = validated_data.pop('bio', '')

        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            role=validated_data.get('role', User.Roles.CUSTOMER),
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
        )

        # Create the matching profile
        if user.role == User.Roles.CUSTOMER:
            CustomerProfile.objects.create(
                user=user,
                phone=phone or phone_number,
                phone_number=phone_number,
                address=address,
                account_type=account_type,
            )
        elif user.role == User.Roles.PROVIDER:
            sc = None
            if service_center_id:
                try:
                    sc = ServiceCenter.objects.get(pk=service_center_id)
                except ServiceCenter.DoesNotExist:
                    pass
            ProviderProfile.objects.create(
                user=user,
                staff_id=staff_id,
                service_center=sc,
            )
        elif user.role == User.Roles.BUSINESS:
            BusinessProfile.objects.create(
                user=user,
                business_name=business_name or f"{user.username}'s Business",
                phone=phone or '0000000000',
                category=category,
                location=location or 'TBD',
                operating_hours=operating_hours,
                bio=bio,
            )
        elif user.role == User.Roles.ADMIN:
            # Admins get a CustomerProfile by default (they can manage everything)
            CustomerProfile.objects.create(user=user)

        return user


# ----------------------------------------------------
# 2. USER (read) SERIALIZER — lightweight
# ----------------------------------------------------
class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'password', 'role', 'first_name', 'last_name')

    def create(self, validated_data):
        """Kept for backward-compat with the old RegisterView."""
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            role=validated_data.get('role', User.Roles.CUSTOMER),
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
        )
        if user.role == User.Roles.CUSTOMER:
            CustomerProfile.objects.create(user=user)
        elif user.role == User.Roles.PROVIDER:
            ProviderProfile.objects.create(user=user)
        elif user.role == User.Roles.BUSINESS:
            BusinessProfile.objects.create(
                user=user,
                business_name=f"{user.username}'s Business",
                phone='0000000000',
                location='TBD',
            )
        elif user.role == User.Roles.ADMIN:
            CustomerProfile.objects.create(user=user)
        return user


# ====================================================
# PROFILE SERIALIZERS
# ====================================================

# ----------------------------------------------------
# 3. CUSTOMER PROFILE SERIALIZER
# ----------------------------------------------------
class CustomerProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True)

    class Meta:
        model = CustomerProfile
        fields = (
            'id', 'username', 'email', 'phone', 'phone_number',
            'address', 'account_type', 'newsletter_opt', 'created_at',
        )


# ----------------------------------------------------
# 4. PROVIDER PROFILE SERIALIZER
# ----------------------------------------------------
class ProviderProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True)
    service_center_name = serializers.CharField(
        source='service_center.name', read_only=True, default=None,
    )

    class Meta:
        model = ProviderProfile
        fields = (
            'id', 'username', 'email', 'staff_id',
            'service_center', 'service_center_name', 'created_at',
        )


# ====================================================
# BUSINESS / SERVICE / BOOKING / REVIEW SERIALIZERS
# ====================================================

# ----------------------------------------------------
# 5. SERVICE SERIALIZER
# ----------------------------------------------------
class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ('id', 'business', 'name', 'price', 'duration', 'description', 'processing_days', 'required_documents', 'created_at')
        read_only_fields = ('business',)


# ----------------------------------------------------
# 6. BUSINESS PROFILE SERIALIZER (Includes services list)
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
            'average_rating', 'services', 'created_at',
        )
        read_only_fields = (
            'is_verified', 'profile_views', 'total_bookings',
            'total_revenue', 'average_rating',
        )


# ----------------------------------------------------
# 7. BOOKING SERIALIZER (With details for list views)
# ----------------------------------------------------
class BookingSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.username', read_only=True)
    business_name = serializers.CharField(source='business.business_name', read_only=True)
    service_name = serializers.SerializerMethodField()
    service_price = serializers.SerializerMethodField()
    expected_completion_date = serializers.DateField(read_only=True)

    def get_service_name(self, obj):
        return obj.service.name if obj.service else 'General Visit'

    def get_service_price(self, obj):
        return float(obj.service.price) if obj.service else None

    class Meta:
        model = Booking
        fields = (
            'id', 'customer', 'customer_name', 'business', 'business_name',
            'service', 'service_name', 'service_price', 'booking_date',
            'time_slot', 'status', 'notes', 'queue_number', 'estimated_wait_time',
            'is_walkin', 'urgency', 'slot_type', 'max_items', 'expected_completion_date',
            'created_at', 'updated_at',
        )
        read_only_fields = ('customer', 'business_name', 'customer_name', 'queue_number', 'estimated_wait_time', 'expected_completion_date')
        extra_kwargs = {
            'service': {'required': False, 'allow_null': True},
            'business': {'required': False},
        }


# ----------------------------------------------------
# 8. REVIEW SERIALIZER
# ----------------------------------------------------
class ReviewSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.username', read_only=True)

    class Meta:
        model = Review
        fields = ('id', 'booking', 'customer', 'customer_name', 'business', 'rating', 'comment', 'created_at')
        read_only_fields = ('customer', 'business')

# ====================================================
# PHASE 4 — GOVERNMENT/SLOT BASED SERIALIZERS
# ====================================================
from .models import ServiceCategory, ServiceType, Slot, SlotBooking
from django.utils import timezone
import datetime

class ServiceCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceCategory
        fields = '__all__'


class ServiceCenterSerializer(serializers.ModelSerializer):
    category_detail = ServiceCategorySerializer(source='category', read_only=True)
    
    class Meta:
        model = ServiceCenter
        fields = '__all__'


class ServiceTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceType
        fields = '__all__'


class SlotSerializer(serializers.ModelSerializer):
    service_type_detail = ServiceTypeSerializer(source='service_type', read_only=True)
    center_detail = ServiceCenterSerializer(source='center', read_only=True)
    provider_name = serializers.CharField(source='provider.user.username', read_only=True, default=None)
    
    class Meta:
        model = Slot
        fields = '__all__'


class SlotBookingSerializer(serializers.ModelSerializer):
    slot_detail = SlotSerializer(source='slot', read_only=True)
    customer_name = serializers.CharField(source='customer.username', read_only=True)
    expected_completion_date = serializers.DateField(read_only=True)

    class Meta:
        model = SlotBooking
        fields = '__all__'
        read_only_fields = ('customer', 'token_number', 'status', 'payment_status', 'created_at', 'updated_at')

    def validate(self, data):
        slot = data.get('slot')
        if not slot:
            return data
            
        # Validation 1: Can't book a slot in the past
        slot_datetime = timezone.make_aware(datetime.datetime.combine(slot.date, slot.start_time))
        if slot_datetime < timezone.now():
            raise serializers.ValidationError({"slot": "Cannot book a slot in the past."})
            
        # Validation 2: Can't book a FULL or CLOSED slot
        if slot.status in [Slot.Statuses.FULL, Slot.Statuses.CLOSED] or slot.booked_count >= slot.capacity:
            raise serializers.ValidationError({"slot": "This slot is already full or closed."})
            
        # Validation 3: Requires documents
        if slot.service_type.requires_documents and not data.get('documents'):
            raise serializers.ValidationError({"documents": "Documents are required for this service type."})
            
        return data

    def create(self, validated_data):
        # We use the locking logic built in Phase 3
        customer = self.context['request'].user
        slot = validated_data['slot']
        documents = validated_data.get('documents')
        
        try:
            return SlotBooking.create_booking(customer=customer, slot=slot, documents=documents)
        except ValueError as e:
            raise serializers.ValidationError({"slot": str(e)})
