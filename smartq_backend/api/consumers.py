import json
from channels.generic.websocket import AsyncJsonWebsocketConsumer

class QueueConsumer(AsyncJsonWebsocketConsumer):
    """
    WebSocket consumer that handles active connections from business dashboards
    and customer queue tracker pages.
    
    Whenever a booking is created or updated, a message is broadcasted through this consumer
    to all connected clients in the room, telling them to refresh their data.
    """
    async def connect(self):
        # Read the business ID from the WebSocket URL (ws/queue/<business_id>/)
        self.business_id = self.scope['url_route']['kwargs']['business_id']
        self.room_group_name = f"business_{self.business_id}"

        # Join the business's real-time channel group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        # Accept the connection
        await self.accept()
        
        # Send initial confirmation message to the client
        await self.send_json({
            "status": "connected",
            "message": f"Successfully joined queue channel: {self.room_group_name}"
        })

    async def disconnect(self, close_code):
        # Leave the business's channel group on disconnect
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    # Receive message from WebSocket (client sending message to server)
    async def receive_json(self, content, **kwargs):
        # For SmartQ, clients only listen for updates from the server,
        # but we can handle client messages here if needed in the future.
        pass

    # Receive message from channel group (server broadcasting to all connected clients)
    async def queue_update(self, event):
        """
        Triggered when a Django view sends a 'queue_update' message to the channel group.
        Broadcasting the update directly to the client's browser.
        """
        # Send message to WebSocket client
        await self.send_json({
            "event": "queue_update",
            "message": event["message"]
        })
