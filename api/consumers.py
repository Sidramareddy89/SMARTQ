import json
from channels.generic.websocket import AsyncJsonWebsocketConsumer

class QueueConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.business_id = self.scope['url_route']['kwargs']['business_id']
        self.room_group_name = f"business_{self.business_id}"

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()
        
        await self.send_json({
            "status": "connected",
            "message": f"Successfully joined queue channel: {self.room_group_name}"
        })

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive_json(self, content, **kwargs):
        pass

    async def queue_update(self, event):
        await self.send_json({
            "event": "queue_update",
            "message": event["message"]
        })


class CenterQueueConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.center_id = self.scope['url_route']['kwargs']['center_id']
        self.room_group_name = f"center_{self.center_id}"

        # Join the channel group for this center
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()
        
        await self.send_json({
            "status": "connected",
            "message": f"Successfully joined center channel: {self.room_group_name}"
        })

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    # Listeners for broadcast events:
    
    async def queue_update(self, event):
        # Generic fallback
        await self.send_json({
            "event": "queue_update",
            "message": event.get("message", "")
        })

    async def slot_updated(self, event):
        await self.send_json({
            "event": "slot_updated",
            "slot_id": event.get("slot_id"),
            "booked_count": event.get("booked_count"),
            "capacity": event.get("capacity"),
            "status": event.get("status")
        })

    async def booking_called(self, event):
        await self.send_json({
            "event": "booking_called",
            "booking_id": event.get("booking_id"),
            "token_number": event.get("token_number"),
            "slot_id": event.get("slot_id")
        })

    async def booking_completed(self, event):
        await self.send_json({
            "event": "booking_completed",
            "booking_id": event.get("booking_id"),
            "token_number": event.get("token_number"),
            "slot_id": event.get("slot_id")
        })

    async def slot_full(self, event):
        await self.send_json({
            "event": "slot_full",
            "slot_id": event.get("slot_id")
        })
