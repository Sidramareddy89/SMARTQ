from django.db.models.signals import post_save
from django.dispatch import receiver
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from .models import Slot, SlotBooking

channel_layer = get_channel_layer()

@receiver(post_save, sender=Slot)
def slot_post_save(sender, instance, created, **kwargs):
    """
    Broadcast slot updates when capacity/status changes.
    """
    if not channel_layer:
        return
        
    room_name = f"center_{instance.center.id}"
    
    # Broadcast general update
    async_to_sync(channel_layer.group_send)(
        room_name,
        {
            "type": "slot_updated",
            "slot_id": instance.id,
            "booked_count": instance.booked_count,
            "capacity": instance.capacity,
            "status": instance.status,
        }
    )
    
    # Broadcast FULL event if capacity reached
    if instance.status == Slot.Statuses.FULL:
        async_to_sync(channel_layer.group_send)(
            room_name,
            {
                "type": "slot_full",
                "slot_id": instance.id,
            }
        )

@receiver(post_save, sender=SlotBooking)
def booking_post_save(sender, instance, created, **kwargs):
    """
    Broadcast booking status changes (called, completed).
    """
    if not channel_layer or not instance.slot:
        return
        
    room_name = f"center_{instance.slot.center.id}"
    
    if instance.status == SlotBooking.Statuses.IN_QUEUE:
        async_to_sync(channel_layer.group_send)(
            room_name,
            {
                "type": "booking_called",
                "booking_id": instance.id,
                "token_number": instance.token_number,
                "slot_id": instance.slot.id,
            }
        )
    elif instance.status == SlotBooking.Statuses.COMPLETED:
        async_to_sync(channel_layer.group_send)(
            room_name,
            {
                "type": "booking_completed",
                "booking_id": instance.id,
                "token_number": instance.token_number,
                "slot_id": instance.slot.id,
            }
        )
