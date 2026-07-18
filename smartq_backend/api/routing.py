from django.urls import re_path
from .consumers import QueueConsumer

websocket_urlpatterns = [
    # WebSocket route: ws/queue/<business_id>/
    # (Matches any digits as the business ID)
    re_path(r'^ws/queue/(?P<business_id>\d+)/$', QueueConsumer.as_asgi()),
]
