from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db.models import Avg

# ----------------------------------------------------
# 1. CUSTOM USER MODEL
# ----------------------------------------------------
class User(AbstractUser):
    class Roles(models.TextChoices):
        CUSTOMER = 'CUSTOMER', 'Customer'
        PROVIDER = 'PROVIDER', 'Provider'
        BUSINESS = 'BUSINESS', 'Business'
        ADMIN = 'ADMIN', 'Admin'

    role = models.CharField(
        max_length=20,
        choices=Roles.choices,
        default=Roles.CUSTOMER,
        help_text="Select whether you are registering as a Customer, Provider, Business, or Admin."
    )
    email = models.EmailField(unique=True, blank=False, null=False)

    def __str__(self):
        return f"{self.username} ({self.role})"


# ----------------------------------------------------
# 2. CUSTOMER PROFILE MODEL
# ----------------------------------------------------
class CustomerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='customer_profile')
    phone = models.CharField(max_length=15, blank=True, null=True)
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    address = models.CharField(max_length=255, blank=True, null=True)
    account_type = models.CharField(
        max_length=20,
        choices=[('standard', 'Standard'), ('premium', 'Premium'), ('student', 'Student')],
        default='standard'
    )
    newsletter_opt = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Customer: {self.user.username}"


# ====================================================
# PHASE 3 — ServiceCategory & ServiceCenter
# (Defined early so ProviderProfile FK works)
# ====================================================

class ServiceCategory(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    icon = models.CharField(max_length=50, blank=True, null=True)
    description = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Service Categories"

    def __str__(self):
        return self.name


class ServiceCenter(models.Model):
    name = models.CharField(max_length=100)
    category = models.ForeignKey(ServiceCategory, on_delete=models.CASCADE, related_name='centers', null=True, blank=True)
    address = models.TextField(blank=True, null=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    opening_time = models.TimeField(null=True, blank=True)
    closing_time = models.TimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    location = models.CharField(max_length=200, blank=True, null=True)  # Backward compatibility

    def __str__(self):
        return self.name


# ----------------------------------------------------
# 2.1 PROVIDER PROFILE
# ----------------------------------------------------
class ProviderProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='provider_profile')
    service_center = models.ForeignKey(ServiceCenter, on_delete=models.SET_NULL, null=True, blank=True)
    staff_id = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Provider: {self.user.username} (Staff #{self.staff_id})"


# ----------------------------------------------------
# 3. BUSINESS PROFILE MODEL (Includes City Level Service Types)
# ----------------------------------------------------
class BusinessProfile(models.Model):
    class Categories(models.TextChoices):
        GOVERNMENT = 'GOVERNMENT', 'Government Services (Aadhaar, PAN, Certificates)'
        DIGITAL = 'DIGITAL', 'Local Digital Services (Print, Scan, Apply)'
        HOSPITAL = 'HOSPITAL', 'Hospital & Clinic Appointment Services'
        SALON = 'SALON', 'Salon, Spa & Wellness Services'
        CYBER_CENTRE = 'CYBER_CENTRE', 'Cyber Centre & Café Bookings'
        IRONING = 'IRONING', 'Ironing & Laundry Services'
        RETAIL = 'RETAIL', 'Retail Shops'
        FOOD = 'FOOD', 'Food & Beverage / Cafes'
        OTHER = 'OTHER', 'Other Local Services (Plumbing, Electrician, etc.)'

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='business_profile')
    business_name = models.CharField(max_length=100, unique=True)
    category = models.CharField(
        max_length=50,
        choices=Categories.choices,
        default=Categories.OTHER
    )
    phone = models.CharField(max_length=15)
    year_established = models.IntegerField(default=2026)
    operating_hours = models.CharField(max_length=100, default="09:00 AM - 08:00 PM")
    location = models.CharField(max_length=200, help_text="Local city/area location, e.g., Indiranagar, Bengaluru")
    bio = models.TextField(max_length=1000, blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    
    profile_views = models.IntegerField(default=0)
    total_bookings = models.IntegerField(default=0)
    total_revenue = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    average_rating = models.FloatField(default=0.0)

    created_at = models.DateTimeField(auto_now_add=True)

    def update_rating(self):
        avg = self.reviews.all().aggregate(Avg('rating'))['rating__avg']
        self.average_rating = round(avg, 1) if avg else 0.0
        self.save(update_fields=['average_rating'])

    def __str__(self):
        return f"Business: {self.business_name} ({self.get_category_display()})"


# ----------------------------------------------------
# 4. BUSINESS SERVICE CATALOG MODEL
# ----------------------------------------------------
class Service(models.Model):
    business = models.ForeignKey(BusinessProfile, on_delete=models.CASCADE, related_name='services')
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    duration = models.IntegerField(help_text="Duration in minutes")
    description = models.TextField(max_length=500, blank=True, null=True)
    
    # Category-specific rules
    processing_days = models.IntegerField(default=0)
    required_documents = models.TextField(blank=True, null=True, help_text="Comma-separated required documents")

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.business.business_name} (₹{self.price})"


# ----------------------------------------------------
# 5. BOOKING / RESERVATION MODEL
# ----------------------------------------------------
class Booking(models.Model):
    class Statuses(models.TextChoices):
        PENDING = 'PENDING', 'Pending Approval'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    business = models.ForeignKey(BusinessProfile, on_delete=models.CASCADE, related_name='bookings')
    service = models.ForeignKey(Service, on_delete=models.SET_NULL, null=True, blank=True, related_name='bookings')
    booking_date = models.DateField()
    time_slot = models.CharField(max_length=20, help_text="e.g. 10:30 AM")
    status = models.CharField(
        max_length=20,
        choices=Statuses.choices,
        default=Statuses.PENDING
    )
    notes = models.TextField(max_length=500, blank=True, null=True)
    
    queue_number = models.IntegerField(default=0, help_text="Automated daily token/queue position")
    estimated_wait_time = models.IntegerField(default=0, help_text="Estimated wait time in minutes")
    
    # Hospital specific rules
    is_walkin = models.BooleanField(default=False)
    urgency = models.CharField(
        max_length=20,
        choices=[('NORMAL', 'Normal'), ('URGENT', 'Urgent'), ('EMERGENCY', 'Emergency')],
        default='NORMAL'
    )
    
    # Supermarket specific rules
    max_items = models.IntegerField(null=True, blank=True)
    slot_type = models.CharField(
        max_length=20,
        choices=[('PICKUP', 'Pickup'), ('DELIVERY', 'Delivery'), ('IN_PERSON', 'In Person')],
        default='IN_PERSON'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def expected_completion_date(self):
        if self.service and self.service.processing_days > 0:
            import datetime
            return self.booking_date + datetime.timedelta(days=self.service.processing_days)
        return self.booking_date

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        
        if is_new:
            todays_bookings = Booking.objects.filter(
                business=self.business,
                booking_date=self.booking_date
            ).count()
            self.queue_number = todays_bookings + 1
            
            pending_in_front = Booking.objects.filter(
                business=self.business,
                booking_date=self.booking_date,
                status__in=[self.Statuses.PENDING, self.Statuses.CONFIRMED]
            ).count()
            service_duration = self.service.duration if self.service else 30
            self.estimated_wait_time = pending_in_front * service_duration
            
        super().save(*args, **kwargs)
        
        if is_new:
            self.business.total_bookings = Booking.objects.filter(business=self.business).count()
            self.business.save(update_fields=['total_bookings'])
            
        if self.status == self.Statuses.COMPLETED:
            total_rev = Booking.objects.filter(
                business=self.business,
                status=self.Statuses.COMPLETED
            ).aggregate(models.Sum('service__price'))['service__price__sum']
            self.business.total_revenue = total_rev or 0.00
            self.business.save(update_fields=['total_revenue'])

    def __str__(self):
        return f"Token #{self.queue_number}: {self.customer.username} @ {self.business.business_name} ({self.status})"


# ----------------------------------------------------
# 6. REVIEWS & RATINGS MODEL
# ----------------------------------------------------
class Review(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='review')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    business = models.ForeignKey(BusinessProfile, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(help_text="Rating from 1 (poor) to 5 (excellent)")
    comment = models.TextField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.business.update_rating()

    def __str__(self):
        return f"Review ({self.rating} stars) for {self.business.business_name}"


# ====================================================
# PHASE 3 — ServiceType, Slot, SlotBooking
# ====================================================

class ServiceType(models.Model):
    name = models.CharField(max_length=100)
    center = models.ForeignKey(ServiceCenter, on_delete=models.CASCADE, related_name='service_types')
    duration_minutes = models.IntegerField()
    fee = models.DecimalField(max_digits=10, decimal_places=2)
    requires_documents = models.BooleanField(default=False)
    required_documents = models.TextField(blank=True, null=True, help_text="Comma-separated required documents")
    processing_days = models.IntegerField(default=0)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.name} ({self.center.name})"


class Slot(models.Model):
    class Statuses(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        FULL = 'FULL', 'Full'
        CLOSED = 'CLOSED', 'Closed'

    service_type = models.ForeignKey(ServiceType, on_delete=models.CASCADE, related_name='slots')
    center = models.ForeignKey(ServiceCenter, on_delete=models.CASCADE, related_name='slots')
    provider = models.ForeignKey(ProviderProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='slots')
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    capacity = models.IntegerField()
    booked_count = models.IntegerField(default=0)
    status = models.CharField(
        max_length=10,
        choices=Statuses.choices,
        default=Statuses.OPEN
    )

    def __str__(self):
        prov_name = f" - Dr. {self.provider.user.username}" if self.provider else ""
        return f"{self.service_type.name}{prov_name} @ {self.center.name}: {self.date} {self.start_time}-{self.end_time}"


class SlotBooking(models.Model):
    class Statuses(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        IN_QUEUE = 'IN_QUEUE', 'In Queue'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'
        NO_SHOW = 'NO_SHOW', 'No Show'

    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='slot_bookings')
    slot = models.ForeignKey(Slot, on_delete=models.CASCADE, related_name='bookings')
    status = models.CharField(
        max_length=20,
        choices=Statuses.choices,
        default=Statuses.PENDING
    )
    token_number = models.IntegerField(null=True, blank=True)
    documents = models.FileField(upload_to='booking_docs/', null=True, blank=True)
    payment_status = models.CharField(max_length=20, default='PENDING')
    
    # Hospital specific rules
    is_walkin = models.BooleanField(default=False)
    urgency = models.CharField(
        max_length=20,
        choices=[('NORMAL', 'Normal'), ('URGENT', 'Urgent'), ('EMERGENCY', 'Emergency')],
        default='NORMAL'
    )
    
    # Supermarket specific rules
    max_items = models.IntegerField(null=True, blank=True)
    slot_type = models.CharField(
        max_length=20,
        choices=[('PICKUP', 'Pickup'), ('DELIVERY', 'Delivery'), ('IN_PERSON', 'In Person')],
        default='IN_PERSON'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def expected_completion_date(self):
        if self.slot.service_type.processing_days > 0:
            import datetime
            return self.slot.date + datetime.timedelta(days=self.slot.service_type.processing_days)
        return self.slot.date

    @classmethod
    def create_booking(cls, customer, slot, documents=None, payment_status='PENDING'):
        from django.db import transaction
        
        with transaction.atomic():
            # Apply select_for_update to lock the Slot row for capacity verification
            locked_slot = Slot.objects.select_for_update().get(pk=slot.pk)
            
            if locked_slot.booked_count >= locked_slot.capacity:
                raise ValueError("Slot capacity exceeded.")
                
            if locked_slot.status == Slot.Statuses.CLOSED:
                raise ValueError("Slot is closed.")

            # Increment booked_count atomically
            locked_slot.booked_count += 1
            if locked_slot.booked_count >= locked_slot.capacity:
                locked_slot.status = Slot.Statuses.FULL
            locked_slot.save()
            
            # Token number is 1-indexed count for the specific slot
            token_number = locked_slot.booked_count
            
            booking = cls.objects.create(
                customer=customer,
                slot=locked_slot,
                status=cls.Statuses.CONFIRMED,
                token_number=token_number,
                documents=documents,
                payment_status=payment_status
            )
            return booking

    def __str__(self):
        return f"SlotToken #{self.token_number}: {self.customer.username} - Slot {self.slot.id}"
