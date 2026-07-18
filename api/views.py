from rest_framework import generics, permissions, status, filters, serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from asgiref.sync import async_to_sync

from .models import CustomerProfile, ProviderProfile, BusinessProfile, Service, Booking, Review
from .permissions import IsCustomer
from .serializers import (
    UserSerializer, RegisterSerializer,
    CustomerProfileSerializer, ProviderProfileSerializer, BusinessProfileSerializer,
    ServiceSerializer, BookingSerializer, ReviewSerializer
)

User = get_user_model()

# Helper to send live WebSocket updates
def broadcast_queue_update(business_id):
    try:
        from channels.layers import get_channel_layer
        channel_layer = get_channel_layer()
        if channel_layer:
            async_to_sync(channel_layer.group_send)(
                f"business_{business_id}",
                {
                    "type": "queue_update",
                    "message": "Queue status changed"
                }
            )
    except ImportError:
        pass


# Helper: generate JWT access token string for a given user
def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return str(refresh.access_token)


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[self.username_field] = serializers.CharField(required=False)
        self.fields['email'] = serializers.EmailField(required=False)

    def validate(self, attrs):
        email = attrs.get('email')
        if email:
            try:
                user = User.objects.get(email__iexact=email)
                attrs[self.username_field] = user.username
            except User.DoesNotExist:
                raise serializers.ValidationError("No account found with this email.")

        data = super().validate(attrs)
        data['success'] = True
        data['token'] = data['access']

        user_data = {
            'id': self.user.id,
            'email': self.user.email,
            'role': self.user.role
        }

        if self.user.role == User.Roles.CUSTOMER:
            profile = getattr(self.user, 'customer_profile', None)
            user_data['firstName'] = self.user.first_name or self.user.username
            user_data['lastName'] = self.user.last_name or ''
            if profile:
                user_data['id'] = profile.id
                user_data['phone'] = profile.phone
                user_data['accountType'] = profile.account_type
            data['customer'] = user_data
        else:
            profile = getattr(self.user, 'business_profile', None)
            user_data['fullName'] = f"{self.user.first_name} {self.user.last_name}".strip() or self.user.username
            if profile:
                user_data['id'] = profile.id
                user_data['businessName'] = profile.business_name
                user_data['phone'] = profile.phone
                user_data['category'] = profile.category
                user_data['location'] = profile.location
                user_data['operatingHours'] = profile.operating_hours
                user_data['bio'] = profile.bio
            data['business'] = user_data

        return data

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


# ----------------------------------------------------
# 2. USER REGISTRATION VIEW (supports all roles)
# ----------------------------------------------------
class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Generate JWT tokens immediately so the user is logged in after registration
        refresh = RefreshToken.for_user(user)

        response_data = {
            'success': True,
            'message': f'{user.get_role_display()} registered successfully.',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role,
                'first_name': user.first_name,
                'last_name': user.last_name,
            },
            'tokens': {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            },
        }

        # Attach role-specific profile data
        if user.role == User.Roles.CUSTOMER or user.role == User.Roles.ADMIN:
            profile = getattr(user, 'customer_profile', None)
            if profile:
                response_data['profile'] = CustomerProfileSerializer(profile).data
        elif user.role == User.Roles.PROVIDER:
            profile = getattr(user, 'provider_profile', None)
            if profile:
                response_data['profile'] = ProviderProfileSerializer(profile).data
        elif user.role == User.Roles.BUSINESS:
            profile = getattr(user, 'business_profile', None)
            if profile:
                response_data['profile'] = BusinessProfileSerializer(profile).data

        return Response(response_data, status=status.HTTP_201_CREATED)


# ----------------------------------------------------
# 2.1 AUTH ME VIEW — returns current user + role + profile
# ----------------------------------------------------
class AuthMeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        data = {
            'success': True,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role,
                'first_name': user.first_name,
                'last_name': user.last_name,
            },
        }

        if user.role == User.Roles.CUSTOMER or user.role == User.Roles.ADMIN:
            profile = getattr(user, 'customer_profile', None)
            if profile:
                data['profile'] = CustomerProfileSerializer(profile).data
                data['profile_type'] = 'customer'
        elif user.role == User.Roles.PROVIDER:
            profile = getattr(user, 'provider_profile', None)
            if profile:
                data['profile'] = ProviderProfileSerializer(profile).data
                data['profile_type'] = 'provider'
        elif user.role == User.Roles.BUSINESS:
            profile = getattr(user, 'business_profile', None)
            if profile:
                data['profile'] = BusinessProfileSerializer(profile).data
                data['profile_type'] = 'business'

        return Response(data)



# ----------------------------------------------------
# 3. GET/UPDATE USER PROFILE VIEW
# ----------------------------------------------------
class UserProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        if user.role in (User.Roles.CUSTOMER, User.Roles.ADMIN):
            profile = get_object_or_404(CustomerProfile, user=user)
            serializer = CustomerProfileSerializer(profile)
            # Return legacy-compatible format for customer frontend
            return Response({
                "success": True,
                "type": "customer",
                "data": serializer.data,
                "customer": {
                    "id": str(user.id),
                    "_id": str(user.id),
                    "firstName": user.first_name,
                    "lastName": user.last_name,
                    "email": user.email,
                    "phone": profile.phone or profile.phone_number or '',
                    "accountType": profile.account_type,
                }
            })
        else:
            profile = get_object_or_404(BusinessProfile, user=user)
            profile.profile_views += 1
            profile.save(update_fields=['profile_views'])
            serializer = BusinessProfileSerializer(profile)
            return Response({
                "success": True,
                "type": "business",
                "data": serializer.data,
                "business": {
                    "id": str(profile.id),
                    "_id": str(profile.id),
                    "businessName": profile.business_name,
                    "fullName": f"{user.first_name} {user.last_name}".strip(),
                    "email": user.email,
                    "phone": profile.phone,
                    "category": profile.get_category_display(),
                    "location": profile.location,
                    "operatingHours": profile.operating_hours,
                }
            })

    def put(self, request):
        return self.patch(request)

    def patch(self, request):
        user = request.user
        data = request.data
        
        if user.role in (User.Roles.CUSTOMER, User.Roles.ADMIN):
            # Update user fields
            update_user = False
            if 'firstName' in data:
                user.first_name = data['firstName']
                update_user = True
            if 'lastName' in data:
                user.last_name = data['lastName']
                update_user = True
            if update_user:
                user.save(update_fields=['first_name', 'last_name'])
                
            profile = get_object_or_404(CustomerProfile, user=user)
            serializer = CustomerProfileSerializer(profile, data=data, partial=True)
        else:
            if 'fullName' in data:
                parts = data['fullName'].split(' ', 1)
                user.first_name = parts[0]
                user.last_name = parts[1] if len(parts) > 1 else ''
                user.save(update_fields=['first_name', 'last_name'])
                
            profile = get_object_or_404(BusinessProfile, user=user)
            serializer = BusinessProfileSerializer(profile, data=data, partial=True)
            
        if serializer.is_valid():
            serializer.save()
            return Response({"success": True, "message": "Profile updated successfully", "data": serializer.data})
        return Response({"success": False, "errors": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)


class CustomerProfileUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsCustomer]

    def patch(self, request):
        user = request.user
        data = request.data
        
        update_user = False
        if 'firstName' in data:
            user.first_name = data['firstName']
            update_user = True
        if 'lastName' in data:
            user.last_name = data['lastName']
            update_user = True
        if update_user:
            user.save(update_fields=['first_name', 'last_name'])
            
        profile = get_object_or_404(CustomerProfile, user=user)
        serializer = CustomerProfileSerializer(profile, data=data, partial=True)
        
        if serializer.is_valid():
            serializer.save()
            return Response({"success": True, "message": "Profile updated successfully", "data": serializer.data})
        return Response({"success": False, "errors": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

# ----------------------------------------------------
# 4. BUSINESS DISCOVERY & DIRECTORIES
# ----------------------------------------------------
class BusinessListView(generics.ListAPIView):
    queryset = BusinessProfile.objects.all()
    serializer_class = BusinessProfileSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [filters.SearchFilter]
    search_fields = ['business_name', 'location', 'category']

    def get_queryset(self):
        queryset = super().get_queryset()
        category = self.request.query_params.get('category', None)
        if category:
            queryset = queryset.filter(category=category)
        return queryset

class BusinessDetailView(generics.RetrieveAPIView):
    queryset = BusinessProfile.objects.all()
    serializer_class = BusinessProfileSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = 'id'


# ----------------------------------------------------
# 5. SERVICE CATALOG CRUD VIEWS
# ----------------------------------------------------
class ServiceCreateView(generics.CreateAPIView):
    serializer_class = ServiceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        business_profile = get_object_or_404(BusinessProfile, user=self.request.user)
        serializer.save(business=business_profile)

class ServiceDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        business_profile = get_object_or_404(BusinessProfile, user=self.request.user)
        return Service.objects.filter(business=business_profile)


# ----------------------------------------------------
# 6. BOOKING ENGINE VIEWS
# ----------------------------------------------------
class BookingCreateView(generics.CreateAPIView):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        service = serializer.validated_data.get('service', None)
        business = serializer.validated_data.get('business', None)
        
        # If a service is provided, derive the business from it
        if service:
            business = service.business
        
        if not business:
            from rest_framework.exceptions import ValidationError
            raise ValidationError("Either 'service' or 'business' must be provided.")
        
        booking = serializer.save(
            customer=self.request.user,
            business=business
        )
        broadcast_queue_update(business.id)



class UserBookingsListView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == User.Roles.ADMIN:
            return Booking.objects.all().order_by('-booking_date', 'queue_number')
        elif user.role == User.Roles.CUSTOMER:
            return Booking.objects.filter(customer=user).order_by('-booking_date', 'queue_number')
        else:
            business_profile = get_object_or_404(BusinessProfile, user=user)
            return Booking.objects.filter(business=business_profile).order_by('-booking_date', 'queue_number')


class UpdateBookingStatusView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def _update(self, request, id):
        booking = get_object_or_404(Booking, id=id)
        user = request.user
        
        is_admin = user.role == User.Roles.ADMIN
        is_business_owner = booking.business.user == user
        is_booking_customer = booking.customer == user

        if not (is_admin or is_business_owner or is_booking_customer):
            return Response({"success": False, "message": "Unauthorized"}, status=status.HTTP_403_FORBIDDEN)

        # Customers can only cancel their own bookings
        new_status = request.data.get('status')
        if is_booking_customer and not is_admin and not is_business_owner:
            if new_status not in ('CANCELLED', 'cancelled'):
                return Response({"success": False, "message": "Customers can only cancel bookings."}, status=status.HTTP_403_FORBIDDEN)

        if new_status not in [choice[0] for choice in Booking.Statuses.choices]:
            return Response({"success": False, "message": f"Invalid status. Valid choices: {[c[0] for c in Booking.Statuses.choices]}"}, status=status.HTTP_400_BAD_REQUEST)
            
        booking.status = new_status
        booking.save()
        
        broadcast_queue_update(booking.business.id)
        
        return Response({
            "success": True,
            "message": f"Booking status updated to {new_status}",
            "data": BookingSerializer(booking).data
        })

    def put(self, request, id):
        return self._update(request, id)

    def patch(self, request, id):
        return self._update(request, id)


# ----------------------------------------------------
# 7. REVIEWS VIEWS
# ----------------------------------------------------
class ReviewCreateView(generics.CreateAPIView):
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        booking = serializer.validated_data['booking']
        
        if booking.customer != self.request.user:
            raise serializers.ValidationError("You can only review your own bookings.")
        if booking.status != Booking.Statuses.COMPLETED:
            raise serializers.ValidationError("You can only review completed services.")
            
        serializer.save(
            customer=self.request.user,
            business=booking.business
        )

# ----------------------------------------------------
# 8. LEGACY FRONTEND COMPATIBILITY VIEWS
# ----------------------------------------------------
class CustomerRegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        data = request.data
        email = data.get('email', '').lower().strip()
        password = data.get('password')
        first_name = data.get('firstName', '')
        last_name = data.get('lastName', '')
        phone = data.get('phone', '')
        account_type = data.get('accountType', 'standard')
        newsletter_opt = data.get('newsletterOpt', False)

        if not email or not password or not first_name:
            return Response({"success": False, "message": "Missing required fields"}, status=status.HTTP_400_BAD_REQUEST)

        if User.objects.filter(email__iexact=email).exists():
            return Response({"success": False, "message": "Email already exists"}, status=status.HTTP_400_BAD_REQUEST)

        # Create user
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            role=User.Roles.CUSTOMER,
            first_name=first_name,
            last_name=last_name
        )

        # Update profile
        profile = get_object_or_404(CustomerProfile, user=user)
        profile.phone = phone
        profile.account_type = account_type
        profile.newsletter_opt = newsletter_opt
        profile.save()

        token = get_tokens_for_user(user)

        return Response({
            "success": True,
            "message": "Customer registered successfully",
            "token": token,
            "customer": {
                "id": str(user.id),
                "_id": str(user.id),
                "email": user.email,
                "firstName": user.first_name,
                "lastName": user.last_name,
                "phone": profile.phone,
                "accountType": profile.account_type
            }
        }, status=status.HTTP_201_CREATED)


class BusinessRegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        data = request.data
        email = data.get('email', '').lower().strip()
        password = data.get('password')
        full_name = data.get('fullName', '')
        business_name = data.get('businessName', '')
        phone = data.get('phone', '')
        category = data.get('category', 'OTHER')
        year_established = data.get('yearEstablished')
        operating_hours = data.get('operatingHours', '09:00 AM - 08:00 PM')
        location = data.get('location', '')
        bio = data.get('bio', '')

        if not email or not password or not business_name or not full_name:
            return Response({"success": False, "message": "Missing required fields"}, status=status.HTTP_400_BAD_REQUEST)

        if User.objects.filter(email__iexact=email).exists() or BusinessProfile.objects.filter(business_name__iexact=business_name).exists():
            return Response({"success": False, "message": "Email or business name already exists"}, status=status.HTTP_400_BAD_REQUEST)

        # Create user
        name_parts = full_name.split(' ', 1)
        first_name = name_parts[0]
        last_name = name_parts[1] if len(name_parts) > 1 else ''

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            role=User.Roles.BUSINESS,
            first_name=first_name,
            last_name=last_name
        )

        # Update profile
        profile = get_object_or_404(BusinessProfile, user=user)
        profile.business_name = business_name
        profile.phone = phone
        profile.category = category
        if year_established:
            try:
                profile.year_established = int(year_established)
            except ValueError:
                pass
        profile.operating_hours = operating_hours
        profile.location = location
        profile.bio = bio
        profile.save()

        token = get_tokens_for_user(user)

        return Response({
            "success": True,
            "message": "Business registered successfully",
            "token": token,
            "business": {
                "id": str(profile.id),
                "_id": str(profile.id),
                "email": user.email,
                "fullName": full_name,
                "businessName": business_name,
                "phone": phone,
                "category": category,
                "location": location,
                "operatingHours": operating_hours
            }
        }, status=status.HTTP_201_CREATED)


class LegacyBusinessListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        businesses = BusinessProfile.objects.all()
        formatted = []
        for b in businesses:
            formatted.append({
                "id": str(b.id),
                "_id": str(b.id),
                "name": b.business_name,
                "owner": f"{b.user.first_name} {b.user.last_name}".strip() or b.user.username,
                "hours": b.operating_hours,
                "category": b.get_category_display(),
                "address": b.location or "Bengaluru",
                "distance": "1.0 km",
                "rating": b.average_rating or 4.5,
                "services": [
                    {
                        "id": str(s.id),
                        "name": s.name,
                        "price": float(s.price),
                        "duration": s.duration
                    } for s in b.services.all()
                ]
            })
        return Response({"success": True, "businesses": formatted})


class LegacyBookingCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != User.Roles.CUSTOMER:
            return Response({"success": False, "message": "Only customers can book seats"}, status=status.HTTP_403_FORBIDDEN)

        data = request.data
        business_id = data.get('businessId')
        booking_date = data.get('bookingDate')
        time_slot = data.get('timeSlot')
        notes = data.get('notes', '')
        service_id = data.get('serviceId')

        if not business_id or not booking_date or not time_slot:
            return Response({"success": False, "message": "Missing required booking details"}, status=status.HTTP_400_BAD_REQUEST)

        business = get_object_or_404(BusinessProfile, id=business_id)
        
        if service_id:
            service = get_object_or_404(Service, id=service_id, business=business)
        else:
            service = business.services.first()
            if not service:
                service = Service.objects.create(
                    business=business,
                    name="General Consultation",
                    price=500.00,
                    duration=30
                )

        is_walkin = data.get('is_walkin', False)
        urgency = data.get('urgency', 'NORMAL')
        max_items = data.get('max_items')
        slot_type = data.get('slot_type', 'IN_PERSON')

        booking = Booking.objects.create(
            customer=request.user,
            business=business,
            service=service,
            booking_date=booking_date,
            time_slot=time_slot,
            notes=notes,
            is_walkin=is_walkin,
            urgency=urgency,
            max_items=max_items,
            slot_type=slot_type
        )

        broadcast_queue_update(business.id)

        return Response({
            "success": True,
            "message": "Booking successful",
            "booking": {
                "id": str(booking.id),
                "_id": str(booking.id),
                "customer": str(booking.customer.id),
                "business": str(booking.business.id),
                "bookingDate": booking.booking_date,
                "timeSlot": booking.time_slot,
                "status": booking.status,
                "queue_number": booking.queue_number,
                "estimated_wait_time": booking.estimated_wait_time,
                "is_walkin": booking.is_walkin,
                "urgency": booking.urgency,
                "max_items": booking.max_items,
                "slot_type": booking.slot_type,
                "expected_completion_date": booking.expected_completion_date.strftime('%Y-%m-%d') if booking.expected_completion_date else ''
            }
        }, status=status.HTTP_201_CREATED)


class LegacyMyBookingsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role == User.Roles.ADMIN:
            bookings = Booking.objects.all().order_by('-booking_date', 'queue_number')
        elif request.user.role == User.Roles.CUSTOMER:
            bookings = Booking.objects.filter(customer=request.user).order_by('-booking_date', 'queue_number')
        else:
            business = get_object_or_404(BusinessProfile, user=request.user)
            bookings = Booking.objects.filter(business=business).order_by('-booking_date', 'queue_number')

        formatted = []
        for b in bookings:
            formatted.append({
                "id": str(b.id),
                "_id": str(b.id),
                "booking_date": b.booking_date.strftime('%Y-%m-%d') if b.booking_date else '',
                "bookingDate": b.booking_date.strftime('%Y-%m-%d') if b.booking_date else '',
                "time_slot": b.time_slot,
                "timeSlot": b.time_slot,
                "status": b.status,
                "queue_number": b.queue_number,
                "estimated_wait_time": b.estimated_wait_time,
                "notes": b.notes,
                "service_name": b.service.name if b.service else 'General Visit',
                "service_price": float(b.service.price) if b.service else None,
                "business_name": b.business.business_name if b.business else '',
                "customer_name": b.customer.username if b.customer else 'Guest',
                "is_walkin": b.is_walkin,
                "urgency": b.urgency,
                "max_items": b.max_items,
                "slot_type": b.slot_type,
                "expected_completion_date": b.expected_completion_date.strftime('%Y-%m-%d') if b.expected_completion_date else '',
                "processing_days": b.service.processing_days if b.service else 0,
                "required_documents": b.service.required_documents if b.service else '',
                "business": {
                    "id": str(b.business.id),
                    "_id": str(b.business.id),
                    "businessName": b.business.business_name,
                    "category": b.business.get_category_display(),
                    "location": b.business.location
                } if b.business else None,
                "customer": {
                    "id": str(b.customer.id),
                    "firstName": b.customer.first_name,
                    "lastName": b.customer.last_name,
                    "email": b.customer.email
                } if b.customer else None
            })
        return Response({"success": True, "bookings": formatted})



class LegacyBusinessBookingsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(BusinessProfile, id=business_id)
        is_admin = request.user.role == User.Roles.ADMIN
        if not is_admin and business.user != request.user:
            return Response({"success": False, "message": "Not authorized to view these bookings"}, status=status.HTTP_403_FORBIDDEN)

        bookings = Booking.objects.filter(business=business).order_by('-booking_date', 'queue_number')
        formatted = []
        for b in bookings:
            formatted.append({
                "id": str(b.id),
                "_id": str(b.id),
                "booking_date": b.booking_date.strftime('%Y-%m-%d') if b.booking_date else '',
                "bookingDate": b.booking_date.strftime('%Y-%m-%d') if b.booking_date else '',
                "time_slot": b.time_slot,
                "timeSlot": b.time_slot,
                "status": b.status,
                "queue_number": b.queue_number,
                "estimated_wait_time": b.estimated_wait_time,
                "notes": b.notes,
                "service_name": b.service.name if b.service else 'General Visit',
                "service_price": float(b.service.price) if b.service else None,
                "is_walkin": b.is_walkin,
                "urgency": b.urgency,
                "max_items": b.max_items,
                "slot_type": b.slot_type,
                "expected_completion_date": b.expected_completion_date.strftime('%Y-%m-%d') if b.expected_completion_date else '',
                "processing_days": b.service.processing_days if b.service else 0,
                "required_documents": b.service.required_documents if b.service else '',
                "customer": {
                    "id": str(b.customer.id),
                    "firstName": b.customer.first_name,
                    "lastName": b.customer.last_name,
                    "email": b.customer.email,
                    "phone": getattr(b.customer, 'customer_profile', None).phone if hasattr(b.customer, 'customer_profile') else ''
                } if b.customer else None
            })
        return Response({"success": True, "bookings": formatted})



class LegacyUpdateBookingStatusView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def _update(self, request, id):
        booking = get_object_or_404(Booking, id=id)
        user = request.user
        is_admin = user.role == User.Roles.ADMIN
        is_business_owner = booking.business.user == user
        is_customer = booking.customer == user

        if not (is_admin or is_business_owner or is_customer):
            return Response({"success": False, "message": "Not authorized for this booking"}, status=status.HTTP_403_FORBIDDEN)

        status_val = request.data.get('status')
        if status_val not in [choice[0] for choice in Booking.Statuses.choices]:
            return Response({"success": False, "message": "Invalid status value"}, status=status.HTTP_400_BAD_REQUEST)

        booking.status = status_val
        booking.save()

        broadcast_queue_update(booking.business.id)

        return Response({
            "success": True,
            "message": "Booking status updated",
            "booking": {
                "id": str(booking.id),
                "_id": str(booking.id),
                "status": booking.status
            }
        })

    def put(self, request, id):
        return self._update(request, id)

    def patch(self, request, id):
        return self._update(request, id)




class LegacyBusinessProfileUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def put(self, request):
        return self.patch(request)

    def patch(self, request):
        business = get_object_or_404(BusinessProfile, user=request.user)
        data = request.data
        
        if 'fullName' in data:
            parts = data['fullName'].split(' ', 1)
            request.user.first_name = parts[0]
            request.user.last_name = parts[1] if len(parts) > 1 else ''
            request.user.save()

        if 'businessName' in data:
            business.business_name = data['businessName']
        if 'phone' in data:
            business.phone = data['phone']
        if 'operatingHours' in data:
            business.operating_hours = data['operatingHours']
        if 'location' in data:
            business.location = data['location']
        if 'bio' in data:
            business.bio = data['bio']
        if 'yearEstablished' in data:
            try:
                business.year_established = int(data['yearEstablished'])
            except ValueError:
                pass
                
        business.save()
        
        return Response({
            "success": True,
            "message": "Profile updated successfully",
            "business": {
                "id": str(business.id),
                "_id": str(business.id),
                "fullName": f"{request.user.first_name} {request.user.last_name}".strip(),
                "businessName": business.business_name,
                "phone": business.phone,
                "location": business.location,
                "operatingHours": business.operating_hours,
                "bio": business.bio
            }
        })


class LegacyBusinessAnalyticsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        business = get_object_or_404(BusinessProfile, user=request.user)
        return Response({
            "success": True,
            "analytics": {
                "totalBookings": business.total_bookings,
                "totalRevenue": float(business.total_revenue),
                "averageRating": business.average_rating,
                "profileViews": business.profile_views,
                "categoryInsights": {
                    "category": business.get_category_display(),
                    "marketShare": "15%",
                    "growthRate": "+28%"
                },
                "peakHours": {
                    "morning": "8:00 AM - 11:00 AM",
                    "forecast": "High demand expected"
                }
            }
        })


class VerifyBusinessView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def put(self, request, id):
        if request.user.role != User.Roles.ADMIN:
            return Response({"success": False, "message": "Only admins can verify businesses"}, status=status.HTTP_403_FORBIDDEN)
        
        business = get_object_or_404(BusinessProfile, id=id)
        is_verified = request.data.get('is_verified', True)
        business.is_verified = is_verified
        business.save()
        return Response({
            "success": True,
            "message": f"Business verification status updated to {is_verified}",
            "business": {
                "id": business.id,
                "businessName": business.business_name,
                "is_verified": business.is_verified
            }
        })


class AdminAnalyticsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != User.Roles.ADMIN:
            return Response({"success": False, "message": "Only admins can view platform analytics"}, status=status.HTTP_403_FORBIDDEN)
        
        total_customers = User.objects.filter(role=User.Roles.CUSTOMER).count()
        total_providers = User.objects.filter(role=User.Roles.BUSINESS).count()
        total_bookings = Booking.objects.count()
        
        from django.db.models import Sum
        total_revenue = BusinessProfile.objects.aggregate(Sum('total_revenue'))['total_revenue__sum'] or 0.00
        
        unverified_count = BusinessProfile.objects.filter(is_verified=False).count()
        
        return Response({
            "success": True,
            "analytics": {
                "totalCustomers": total_customers,
                "totalProviders": total_providers,
                "totalBookings": total_bookings,
                "totalRevenue": float(total_revenue),
                "unverifiedCount": unverified_count
            }
        })


# ====================================================
# PHASE 4 — DRF API VIEWSETS (CORE FLOWS)
# ====================================================

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from django.utils import timezone
import datetime

from .models import ServiceCategory, ServiceCenter, ServiceType, Slot, SlotBooking
from .serializers import (
    ServiceCategorySerializer, ServiceCenterSerializer,
    ServiceTypeSerializer, SlotSerializer, SlotBookingSerializer
)
from .permissions import IsCustomer, IsProvider, IsAdmin

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


class AdminOrReadOnlyPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_authenticated and request.user.role == User.Roles.ADMIN


# ----------------------------------------------------
# 1. PUBLIC / CUSTOMER ENDPOINTS
# ----------------------------------------------------

class ServiceCategoryViewSet(viewsets.ModelViewSet):
    queryset = ServiceCategory.objects.all()
    serializer_class = ServiceCategorySerializer
    pagination_class = StandardResultsSetPagination
    permission_classes = [AdminOrReadOnlyPermission]


class ServiceCenterViewSet(viewsets.ModelViewSet):
    queryset = ServiceCenter.objects.filter(is_active=True)
    serializer_class = ServiceCenterSerializer
    pagination_class = StandardResultsSetPagination
    permission_classes = [AdminOrReadOnlyPermission]

    def get_queryset(self):
        qs = super().get_queryset()
        category = self.request.query_params.get('category')
        city = self.request.query_params.get('city')
        if category:
            if category.isdigit():
                qs = qs.filter(category_id=category)
            else:
                qs = qs.filter(category__slug=category)
        if city:
            qs = qs.filter(address__icontains=city) | qs.filter(location__icontains=city)
        return qs

    @action(detail=True, methods=['get'])
    def services(self, request, pk=None):
        """list service types at a center"""
        center = self.get_object()
        services = ServiceType.objects.filter(center=center)
        serializer = ServiceTypeSerializer(services, many=True)
        return Response(serializer.data)


class ServiceTypeViewSet(viewsets.ModelViewSet):
    queryset = ServiceType.objects.all()
    serializer_class = ServiceTypeSerializer
    pagination_class = StandardResultsSetPagination
    permission_classes = [AdminOrReadOnlyPermission]

    @action(detail=True, methods=['get'])
    def slots(self, request, pk=None):
        """list available slots for a date"""
        service_type = self.get_object()
        date_str = request.query_params.get('date')
        if date_str:
            try:
                date_obj = datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                return Response({"error": "Invalid date format, use YYYY-MM-DD"}, status=status.HTTP_400_BAD_REQUEST)
        else:
            date_obj = timezone.now().date()
            
        slots = Slot.objects.filter(
            service_type=service_type, 
            date=date_obj,
            status=Slot.Statuses.OPEN
        )
        serializer = SlotSerializer(slots, many=True)
        return Response(serializer.data)


class SlotBookingViewSet(viewsets.ModelViewSet):
    queryset = SlotBooking.objects.all().order_by('-created_at')
    serializer_class = SlotBookingSerializer
    pagination_class = StandardResultsSetPagination
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        # Non-admins can only see their own bookings
        if self.request.user.role != User.Roles.ADMIN:
            qs = qs.filter(customer=self.request.user)
        return qs

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def mine(self, request):
        """customer's own bookings"""
        qs = self.get_queryset().filter(customer=request.user)
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def history(self, request):
        """Customer's past bookings (completed, cancelled, no-show)"""
        status_param = request.query_params.get('status')
        from_date = request.query_params.get('from')
        to_date = request.query_params.get('to')

        qs = self.get_queryset().filter(status__in=[SlotBooking.Statuses.COMPLETED, SlotBooking.Statuses.CANCELLED, SlotBooking.Statuses.NO_SHOW])
        
        if status_param:
            qs = qs.filter(status=status_param)
        if from_date:
            qs = qs.filter(slot__date__gte=from_date)
        if to_date:
            qs = qs.filter(slot__date__lte=to_date)
            
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def cancel(self, request, pk=None):
        booking = self.get_object()
        if booking.status in [SlotBooking.Statuses.COMPLETED, SlotBooking.Statuses.CANCELLED]:
            return Response({"error": "Cannot cancel completed or already cancelled booking"}, status=status.HTTP_400_BAD_REQUEST)
        
        booking.status = SlotBooking.Statuses.CANCELLED
        booking.save()
        
        # Free up the slot capacity
        slot = booking.slot
        if slot.booked_count > 0:
            slot.booked_count -= 1
            if slot.status == Slot.Statuses.FULL and slot.booked_count < slot.capacity:
                slot.status = Slot.Statuses.OPEN
            slot.save()
            
        return Response({"status": "Booking cancelled successfully"})


# ----------------------------------------------------
# 2. PROVIDER ENDPOINTS
# ----------------------------------------------------

class ProviderBookingViewSet(viewsets.GenericViewSet):
    """Endpoints for Provider to manage bookings at their Service Center"""
    serializer_class = SlotBookingSerializer
    permission_classes = [IsProvider]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        user = self.request.user
        try:
            profile = user.provider_profile
            return SlotBooking.objects.filter(slot__center=profile.service_center).order_by('slot__date', 'slot__start_time', 'token_number')
        except Exception:
            return SlotBooking.objects.none()

    @action(detail=False, methods=['get'])
    def today(self, request):
        today = timezone.now().date()
        qs = self.get_queryset().filter(slot__date=today)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def history(self, request):
        """Provider's past bookings (completed, cancelled, no-show)"""
        status_param = request.query_params.get('status')
        from_date = request.query_params.get('from')
        to_date = request.query_params.get('to')

        qs = self.get_queryset().filter(status__in=[SlotBooking.Statuses.COMPLETED, SlotBooking.Statuses.CANCELLED, SlotBooking.Statuses.NO_SHOW])
        
        if status_param:
            qs = qs.filter(status=status_param)
        if from_date:
            qs = qs.filter(slot__date__gte=from_date)
        if to_date:
            qs = qs.filter(slot__date__lte=to_date)
            
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def call_next(self, request, pk=None):
        booking = self.get_object()
        booking.status = SlotBooking.Statuses.IN_QUEUE
        booking.save()
        
        # In Phase 5 we'll trigger a real-time event
        try:
            from channels.layers import get_channel_layer
            channel_layer = get_channel_layer()
            if channel_layer:
                async_to_sync(channel_layer.group_send)(
                    f"center_{booking.slot.center.id}",
                    {"type": "queue_update", "message": f"Token {booking.token_number} called"}
                )
        except ImportError:
            pass
            
        return Response({"status": "Booking marked as in queue"})

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        booking = self.get_object()
        booking.status = SlotBooking.Statuses.COMPLETED
        booking.save()
        return Response({"status": "Booking marked as completed"})


class ProviderSlotViewSet(viewsets.ModelViewSet):
    """Endpoints for Provider to manage slots at their Service Center"""
    serializer_class = SlotSerializer
    permission_classes = [IsProvider]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        user = self.request.user
        try:
            profile = user.provider_profile
            return Slot.objects.filter(center=profile.service_center).order_by('-date', '-start_time')
        except Exception:
            return Slot.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        serializer.save(center=user.provider_profile.service_center)


# ----------------------------------------------------
# 3. ADMIN OVERVIEW ENDPOINT
# ----------------------------------------------------

class AdminGovOverviewView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        today = timezone.now().date()
        
        bookings_today = SlotBooking.objects.filter(slot__date=today).count()
        centers_active = ServiceCenter.objects.filter(is_active=True).count()
        
        total_bookings = SlotBooking.objects.count()
        no_shows = SlotBooking.objects.filter(status=SlotBooking.Statuses.NO_SHOW).count()
        no_show_rate = round((no_shows / total_bookings * 100), 2) if total_bookings > 0 else 0
        
        from django.db.models import Count
        categories = ServiceCategory.objects.annotate(
            booking_count=Count('centers__slots__bookings')
        ).values('name', 'booking_count')
        
        return Response({
            "success": True,
            "overview": {
                "bookings_today": bookings_today,
                "centers_active": centers_active,
                "no_show_rate": f"{no_show_rate}%",
                "category_breakdown": list(categories)
            }
        })

