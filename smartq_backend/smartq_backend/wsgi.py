import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_SETTINGS', 'smartq_backend.settings')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartq_backend.settings')

application = get_wsgi_application()
