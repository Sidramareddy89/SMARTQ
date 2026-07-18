import os
from django.core.asgi import get_asgi_application

# Initialize Django ASGI application early to ensure AppRegistry is populated before importing consumers/routing
os.environ.setdefault('DJANGO_SETTINGS_SETTINGS', 'smartq_backend.settings')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartq_backend.settings')
django_asgi_app = get_asgi_application()

try:
    from channels.routing import ProtocolTypeRouter, URLRouter
    from channels.security.websocket import AllowedHostsOriginValidator
    from api.middleware import JWTAuthMiddleware
    import api.routing

    application = ProtocolTypeRouter({
        # Handles standard HTTP requests
        "http": django_asgi_app,
        
        # Handles WebSocket queue/booking connections
        "websocket": AllowedHostsOriginValidator(
            JWTAuthMiddleware(
                URLRouter(
                    api.routing.websocket_urlpatterns
                )
            )
        ),
    })
except ImportError:
    # Fallback to standard HTTP ASGI if channels is not installed
    application = django_asgi_app
