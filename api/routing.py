from django.urls import re_path
from .consumers import QueueConsumer, CenterQueueConsumer

websocket_urlpatterns = [
    # Legacy
    re_path(r'^ws/queue/(?P<business_id>\d+)/$', QueueConsumer.as_asgi()),
    # Phase 5 real-time layer
    re_path(r'^ws/center/(?P<center_id>\d+)/$', CenterQueueConsumer.as_asgi()),
]
