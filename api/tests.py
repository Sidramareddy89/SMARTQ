import datetime
import threading
from django.test import TransactionTestCase
from django.db import connections, transaction
from django.contrib.auth import get_user_model
from .models import ServiceCategory, ServiceCenter, ServiceType, Slot, SlotBooking

User = get_user_model()

class SlotBookingConcurrencyTestCase(TransactionTestCase):
    # TransactionTestCase allows testing actual multi-threaded transactions 
    # without automatic rolling back of the main thread transaction.

    def setUp(self):
        # Create Category
        self.category = ServiceCategory.objects.create(
            name="Government Services",
            slug="government-services"
        )
        
        # Create Center
        self.center = ServiceCenter.objects.create(
            name="Aadhaar Seva Kendra",
            category=self.category,
            address="123 Main St",
            latitude=12.9716,
            longitude=77.5946,
            phone="1234567890",
            opening_time=datetime.time(9, 0),
            closing_time=datetime.time(17, 0)
        )
        
        # Create ServiceType
        self.service_type = ServiceType.objects.create(
            name="Aadhaar Update",
            center=self.center,
            duration_minutes=15,
            fee=50.00,
            requires_documents=True,
            processing_days=3
        )
        
        # Create a Slot with capacity of exactly 1
        self.slot = Slot.objects.create(
            service_type=self.service_type,
            center=self.center,
            date=datetime.date.today(),
            start_time=datetime.time(10, 0),
            end_time=datetime.time(10, 15),
            capacity=1,
            booked_count=0,
            status=Slot.Statuses.OPEN
        )

        # Create two distinct customer users
        self.customer1 = User.objects.create_user(
            username="cust1",
            email="cust1@example.com",
            password="password123",
            role=User.Roles.CUSTOMER
        )
        self.customer2 = User.objects.create_user(
            username="cust2",
            email="cust2@example.com",
            password="password123",
            role=User.Roles.CUSTOMER
        )

    def test_simultaneous_booking_exceeding_capacity(self):
        """
        Simulate two simultaneous booking requests for the last available capacity (1)
        on a slot. Ensure only one successfully books and the other fails or is blocked.
        """
        results = []
        errors = []

        def attempt_booking(customer):
            # Close existing connection to force thread to open a new one
            connections.close_all()
            try:
                # Attempt to create slot booking using classmethod
                booking = SlotBooking.create_booking(
                    customer=customer,
                    slot=self.slot
                )
                results.append(booking)
            except Exception as e:
                errors.append(e)
            finally:
                connections.close_all()

        # Start two threads representing concurrent users booking at the same exact instant
        t1 = threading.Thread(target=attempt_booking, args=(self.customer1,))
        t2 = threading.Thread(target=attempt_booking, args=(self.customer2,))

        t1.start()
        t2.start()

        t1.join()
        t2.join()

        # Retrieve the updated slot details from database
        self.slot.refresh_from_db()

        # Assertions
        # 1. Total successfully created SlotBookings must be exactly 1
        self.assertEqual(SlotBooking.objects.filter(slot=self.slot).count(), 1)
        
        # 2. Slot's booked_count must be exactly 1 (not exceeding capacity of 1)
        self.assertEqual(self.slot.booked_count, 1)
        
        # 3. Slot status should be updated to FULL
        self.assertEqual(self.slot.status, Slot.Statuses.FULL)

        # 4. One booking succeeded, and one failed with ValueError or DB Lock exception
        self.assertEqual(len(results), 1)
        self.assertEqual(len(errors), 1)
        
        # Validate that the error is either capacity exceeded (ValueError) or DB OperationalError
        self.assertTrue(
            isinstance(errors[0], ValueError) or 
            "database is locked" in str(errors[0]).lower() or
            "lock" in str(errors[0]).lower()
        )
        print(f"Concurrency Test Successful: {len(results)} succeeded, {len(errors)} failed with: {errors[0]}")


from rest_framework.test import APITestCase
from django.urls import reverse
from rest_framework import status
from django.utils import timezone

class Phase4APITestCase(APITestCase):
    def setUp(self):
        # Users
        self.customer = User.objects.create_user(username="cust", email="cust@test.com", password="pw", role=User.Roles.CUSTOMER)
        self.provider = User.objects.create_user(username="prov", email="prov@test.com", password="pw", role=User.Roles.PROVIDER)
        self.admin = User.objects.create_user(username="admin", email="admin@test.com", password="pw", role=User.Roles.ADMIN)
        
        # Domain Models
        self.category = ServiceCategory.objects.create(name="Health", slug="health")
        self.center = ServiceCenter.objects.create(name="City Hospital", category=self.category, is_active=True)
        self.service_type = ServiceType.objects.create(name="Checkup", center=self.center, duration_minutes=30, fee=100.0, requires_documents=True)
        
        # Provider Profile attached to Center
        from .models import ProviderProfile
        ProviderProfile.objects.create(user=self.provider, service_center=self.center)

        # Slot for Tomorrow
        tomorrow = timezone.now().date() + datetime.timedelta(days=1)
        self.slot = Slot.objects.create(
            service_type=self.service_type, center=self.center, date=tomorrow,
            start_time=datetime.time(10,0), end_time=datetime.time(10,30),
            capacity=2, status=Slot.Statuses.OPEN
        )
        
        # Slot for Yesterday (Past)
        yesterday = timezone.now().date() - datetime.timedelta(days=1)
        self.past_slot = Slot.objects.create(
            service_type=self.service_type, center=self.center, date=yesterday,
            start_time=datetime.time(10,0), end_time=datetime.time(10,30),
            capacity=2, status=Slot.Statuses.OPEN
        )

    def test_public_endpoints(self):
        # GET /api/categories/
        resp = self.client.get('/api/categories/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('results', resp.data)
        self.assertEqual(len(resp.data['results']), 1)
        
        # GET /api/centers/?category=health
        resp = self.client.get('/api/centers/', {'category': 'health'})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data['results']), 1)
        
        # GET /api/centers/<id>/services/
        resp = self.client.get(f'/api/centers/{self.center.id}/services/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)

    def test_booking_validation_failures(self):
        self.client.force_authenticate(user=self.customer)
        
        # Fail: Booking past slot
        resp = self.client.post('/api/bookings/', {'slot': self.past_slot.id})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('slot', resp.data)
        self.assertIn('Cannot book a slot in the past', str(resp.data['slot']))
        
        # Fail: Requires documents but none provided
        resp = self.client.post('/api/bookings/', {'slot': self.slot.id})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('documents', resp.data)

    def test_booking_happy_path(self):
        self.client.force_authenticate(user=self.customer)
        
        # Success: Provide mock document value (usually a file, but simple test)
        # Note: In DRF FileField, we could pass a SimpleUploadedFile, but since we are just 
        # testing validation logic, let's update requires_documents temporarily to False to test pure booking.
        self.service_type.requires_documents = False
        self.service_type.save()
        
        resp = self.client.post('/api/bookings/', {'slot': self.slot.id})
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data['status'], 'CONFIRMED')
        self.assertEqual(resp.data['token_number'], 1)
        
        booking_id = resp.data['id']
        
        # Test my-bookings endpoint
        resp2 = self.client.get('/api/bookings/mine/')
        self.assertEqual(resp2.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp2.data['results']), 1)

        # Customer Cancels Booking
        resp3 = self.client.post(f'/api/bookings/{booking_id}/cancel/')
        self.assertEqual(resp3.status_code, status.HTTP_200_OK)
        self.slot.refresh_from_db()
        self.assertEqual(self.slot.booked_count, 0) # Capacity restored

    def test_provider_endpoints(self):
        self.client.force_authenticate(user=self.provider)
        
        # Create a valid booking first
        self.service_type.requires_documents = False
        self.service_type.save()
        b = SlotBooking.create_booking(customer=self.customer, slot=self.slot)
        
        # GET provider today's bookings (should be empty since slot is tomorrow)
        resp = self.client.get('/api/provider/bookings/today/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 0)
        
        # Update slot to today for test
        self.slot.date = timezone.now().date()
        self.slot.save()
        
        resp2 = self.client.get('/api/provider/bookings/today/')
        self.assertEqual(len(resp2.data), 1)
        
        # Provider updates status to call_next
        resp3 = self.client.post(f'/api/provider/bookings/{b.id}/call_next/')
        self.assertEqual(resp3.status_code, status.HTTP_200_OK)
        b.refresh_from_db()
        self.assertEqual(b.status, SlotBooking.Statuses.IN_QUEUE)

    def test_admin_endpoints(self):
        self.client.force_authenticate(user=self.admin)
        
        # GET Overview
        resp = self.client.get('/api/admin/overview/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(resp.data['success'])
        self.assertEqual(resp.data['overview']['centers_active'], 1)
