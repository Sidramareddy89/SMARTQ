from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db.models import Avg

# ----------------------------------------------------
# 1. CUSTOM USER MODEL
# ----------------------------------------------------
class User(AbstractUser):
    """
    Extends the default Django User model to include roles.
    This separates Customer accounts from Business Owner accounts.
    """
    class Roles(models.TextChoices):
        CUSTOMER = 'CUSTOMER', 'Customer'
        BUSINESS = 'BUSINESS', 'Business'

    role = models.CharField(
        max_length=20,
        choices=Roles.choices,
        default=Roles.CUSTOMER,
        help_text="Select whether you are registering as a Customer or a Business Owner."
    )
    
    # Overwrite email to make it unique and required
    email = models.EmailField(unique=True, blank=False, null=False)

    def __str__(self):
        return f"{self.username} ({self.role})"


# ----------------------------------------------------
# 2. CUSTOMER PROFILE MODEL
# ----------------------------------------------------
class CustomerProfile(models.Model):
    """
    Stores specific details for Customer users.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='customer_profile')
    phone = models.CharField(max_length=15, blank=True, null=True)
    account_type = models.CharField(
        max_length=20,
        choices=[('standard', 'Standard'), ('premium', 'Premium'), ('student', 'Student')],
        default='standard'
    )
    newsletter_opt = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Customer: {self.user.username}"


# ----------------------------------------------------
# 3. BUSINESS PROFILE MODEL (Includes City Level Service Types)
# ----------------------------------------------------
class BusinessProfile(models.Model):
    """
    Stores specific details for Business/Provider users.
    Includes options for all types of government, digital, health, and local services.
    """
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
    
    # Analytics fields (Real-time updates)
    profile_views = models.IntegerField(default=0)
    total_bookings = models.IntegerField(default=0)
    total_revenue = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    average_rating = models.FloatField(default=0.0)

    created_at = models.DateTimeField(auto_now_add=True)

    def update_rating(self):
        """Recalculates the average rating based on reviews."""
        avg = self.reviews.all().aggregate(Avg('rating'))['rating__avg']
        self.average_rating = round(avg, 1) if avg else 0.0
        self.save(update_fields=['average_rating'])

    def __str__(self):
        return f"Business: {self.business_name} ({self.get_category_display()})"


# ----------------------------------------------------
# 4. BUSINESS SERVICE CATALOG MODEL
# ----------------------------------------------------
class Service(models.Model):
    """
    Represents specific services offered by a Business.
    (e.g., Aadhaar correction, Haircut, Ironing, Doctor checkup)
    """
    business = models.ForeignKey(BusinessProfile, on_delete=models.CASCADE, related_name='services')
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    duration = models.IntegerField(help_text="Duration in minutes")
    description = models.TextField(max_length=500, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.business.business_name} (₹{self.price})"


# ----------------------------------------------------
# 5. BOOKING / RESERVATION MODEL
# ----------------------------------------------------
class Booking(models.Model):
    """
    Represents a booking made by a customer.
    Tracks queue position, status, and estimated wait times in real-time.
    """
    class Statuses(models.TextChoices):
        PENDING = 'pending', 'Pending Approval'
        CONFIRMED = 'confirmed', 'Confirmed'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    business = models.ForeignKey(BusinessProfile, on_delete=models.CASCADE, related_name='bookings')
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='bookings')
    booking_date = models.DateField()
    time_slot = models.CharField(max_length=20, help_text="e.g. 10:30 AM")
    status = models.CharField(
        max_length=20,
        choices=Statuses.choices,
        default=Statuses.PENDING
    )
    notes = models.TextField(max_length=500, blank=True, null=True)
    
    # Queue fields
    queue_number = models.IntegerField(default=0, help_text="Automated daily token/queue position")
    estimated_wait_time = models.IntegerField(default=0, help_text="Estimated wait time in minutes")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        """
        Custom save method to auto-assign queue numbers and calculate wait times.
        """
        is_new = self.pk is None
        
        # 1. Assign queue number for new bookings for that business on that date
        if is_new:
            todays_bookings = Booking.objects.filter(
                business=self.business,
                booking_date=self.booking_date
            ).count()
            self.queue_number = todays_bookings + 1
            
            # 2. Estimate wait time: (number of pending bookings in front) * (service duration)
            pending_in_front = Booking.objects.filter(
                business=self.business,
                booking_date=self.booking_date,
                status__in=[self.Statuses.PENDING, self.Statuses.CONFIRMED]
            ).count()
            self.estimated_wait_time = pending_in_front * self.service.duration
            
        super().save(*args, **kwargs)
        
        # 3. Update business analytics counts
        if is_new:
            self.business.total_bookings = Booking.objects.filter(business=self.business).count()
            self.business.save(update_fields=['total_bookings'])
            
        if self.status == self.Statuses.COMPLETED:
            # Add service price to business revenue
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
    """
    Stores customer feedback for completed service bookings.
    """
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='review')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    business = models.ForeignKey(BusinessProfile, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(help_text="Rating from 1 (poor) to 5 (excellent)")
    comment = models.TextField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update the business rating whenever a review is posted
        self.business.update_rating()

    def __str__(self):
        return f"Review ({self.rating} stars) for {self.business.business_name}"
