from rest_framework import generics, permissions, status, filters
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

# Import Channels Layer to broadcast real-time queue changes
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from .models import CustomerProfile, BusinessProfile, Service, Booking, Review
from .serializers import (
    UserSerializer, CustomerProfileSerializer, BusinessProfileSerializer,
    ServiceSerializer, BookingSerializer, ReviewSerializer
)

User = get_user_model()

# Helper to send live WebSocket updates
def broadcast_queue_update(business_id):
    """
    Utility function that sends a WebSocket event to all clients listening to a specific
    business's queue updates (e.g. business owner dashboard, and customer live queue tracker).
    """
    channel_layer = get_channel_layer()
    if channel_layer:
        # Group name is matching the one defined in consumer.py: business_<id>
        async_to_sync(channel_layer.group_send)(
            f"business_{business_id}",
            {
                "type": "queue_update",
                "message": "Queue status changed"
            }
        )

# ----------------------------------------------------
# 1. CUSTOM LOGIN VIEW (Returns user metadata + token)
# ----------------------------------------------------
class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Customizing the JWT token response to return user profile data directly,
    making it simple for frontend login state management.
    """
    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = {
            'id': self.user.id,
            'username': self.user.username,
            'email': self.user.email,
            'role': self.user.role
        }
        # Check if profile is active and return profile ID
        if self.user.role == User.Roles.CUSTOMER:
            profile = getattr(self.user, 'customer_profile', None)
            if profile:
                data['user']['profile_id'] = profile.id
        elif self.user.role == User.Roles.BUSINESS:
            profile = getattr(self.user, 'business_profile', None)
            if profile:
                data['user']['profile_id'] = profile.id
                data['user']['business_name'] = profile.business_name
        return data

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


# ----------------------------------------------------
# 2. USER REGISTRATION VIEW
# ----------------------------------------------------
class RegisterView(generics.CreateAPIView):
    """
    Public endpoint for registering a new customer or business owner.
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.AllowAny]


# ----------------------------------------------------
# 3. GET/UPDATE USER PROFILE VIEW
# ----------------------------------------------------
class UserProfileView(APIView):
    """
    Retrieves or updates the logged-in user's profile information.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        if user.role == User.Roles.CUSTOMER:
            profile = get_object_or_404(CustomerProfile, user=user)
            serializer = CustomerProfileSerializer(profile)
            return Response({"success": True, "type": "customer", "data": serializer.data})
        else:
            profile = get_object_or_404(BusinessProfile, user=user)
            # Increase profile view counter for demonstration
            profile.profile_views += 1
            profile.save(update_fields=['profile_views'])
            serializer = BusinessProfileSerializer(profile)
            return Response({"success": True, "type": "business", "data": serializer.data})

    def put(self, request):
        user = request.user
        if user.role == User.Roles.CUSTOMER:
            profile = get_object_or_404(CustomerProfile, user=user)
            serializer = CustomerProfileSerializer(profile, data=request.data, partial=True)
        else:
            profile = get_object_or_404(BusinessProfile, user=user)
            serializer = BusinessProfileSerializer(profile, data=request.data, partial=True)
            
        if serializer.is_valid():
            serializer.save()
            return Response({"success": True, "message": "Profile updated successfully", "data": serializer.data})
        return Response({"success": False, "errors": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)


# ----------------------------------------------------
# 4. BUSINESS DISCOVERY & DIRECTORIES
# ----------------------------------------------------
class BusinessListView(generics.ListAPIView):
    """
    Public listing of all registered businesses.
    Allows searching by name, location, and filtering by service category.
    """
    queryset = BusinessProfile.objects.all()
    serializer_class = BusinessProfileSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [filters.SearchFilter]
    # Allow searches in business_name, location, and category fields
    search_fields = ['business_name', 'location', 'category']

    def get_queryset(self):
        queryset = super().get_queryset()
        category = self.request.query_params.get('category', None)
        if category:
            queryset = queryset.filter(category=category)
        return queryset

class BusinessDetailView(generics.RetrieveAPIView):
    """
    Retrieves detailed business profile including their catalog of services.
    """
    queryset = BusinessProfile.objects.all()
    serializer_class = BusinessProfileSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = 'id'


# ----------------------------------------------------
# 5. SERVICE CATALOG CRUD VIEWS
# ----------------------------------------------------
class ServiceCreateView(generics.CreateAPIView):
    """
    Allows a business owner to add a new service to their catalog.
    """
    serializer_class = ServiceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        # Auto-link the service to the logged-in user's business profile
        business_profile = get_object_or_404(BusinessProfile, user=self.request.user)
        serializer.save(business=business_profile)

class ServiceDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Handles viewing, updating, or deleting a specific service.
    Restricted to the business owner who created the service.
    """
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        # Ensure business owners can only update/delete their own services
        business_profile = get_object_or_404(BusinessProfile, user=self.request.user)
        return Service.objects.filter(business=business_profile)


# ----------------------------------------------------
# 6. BOOKING ENGINE VIEWS
# ----------------------------------------------------
class BookingCreateView(generics.CreateAPIView):
    """
    Allows customers to create a new appointment booking.
    Auto-assigns token queue numbers and calculates initial wait time.
    """
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        # Customers can only book services for other businesses
        service = serializer.validated_data['service']
        booking = serializer.save(
            customer=self.request.user,
            business=service.business
        )
        # Broadcast real-time queue update to the business owner's dashboard
        broadcast_queue_update(service.business.id)


class UserBookingsListView(generics.ListAPIView):
    """
    Returns bookings list depending on user role:
    - Customers: view their booking history.
    - Business: view all reservations/tokens booked at their shop.
    """
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == User.Roles.CUSTOMER:
            return Booking.objects.filter(customer=user).order_by('-booking_date', 'queue_number')
        else:
            business_profile = get_object_or_404(BusinessProfile, user=user)
            return Booking.objects.filter(business=business_profile).order_by('-booking_date', 'queue_number')


class UpdateBookingStatusView(APIView):
    """
    Updates the booking status (pending -> confirmed -> completed/cancelled).
    Triggers real-time websocket updates so the customer and owner see progress live!
    """
    permission_classes = [permissions.IsAuthenticated]

    def put(self, request, id):
        booking = get_object_or_404(Booking, id=id)
        
        # Verify the logged-in user is the owner of the business being booked
        if booking.business.user != request.user:
            return Response({"success": False, "message": "Unauthorized"}, status=status.HTTP_403_FORBIDDEN)
            
        new_status = request.data.get('status')
        if new_status not in [choice[0] for choice in Booking.Statuses.choices]:
            return Response({"success": False, "message": "Invalid status value"}, status=status.HTTP_400_BAD_REQUEST)
            
        booking.status = new_status
        booking.save()
        
        # Real-time synchronization
        broadcast_queue_update(booking.business.id)
        
        return Response({
            "success": True,
            "message": f"Booking status updated to {new_status}",
            "data": BookingSerializer(booking).data
        })


# ----------------------------------------------------
# 7. REVIEWS VIEWS
# ----------------------------------------------------
class ReviewCreateView(generics.CreateAPIView):
    """
    Submit feedback/rating for a completed service booking.
    """
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        booking = serializer.validated_data['booking']
        
        # Safety checks
        if booking.customer != self.request.user:
            raise serializers.ValidationError("You can only review your own bookings.")
        if booking.status != Booking.Statuses.COMPLETED:
            raise serializers.ValidationError("You can only review completed services.")
            
        serializer.save(
            customer=self.request.user,
            business=booking.business
        )
