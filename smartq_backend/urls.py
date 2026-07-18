from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),  # Includes all REST API endpoints
    
    # Direct routes to serve the frontend pages (Beginner-friendly: serves directly from Django!)
    path('', TemplateView.as_view(template_name='index.html'), name='index'),
    path('index.html', TemplateView.as_view(template_name='index.html')),
    path('login.html', TemplateView.as_view(template_name='login.html'), name='login'),
    path('phonex.html', TemplateView.as_view(template_name='phonex.html'), name='customer_register'),
    path('iiradian.html', TemplateView.as_view(template_name='iiradian.html'), name='business_register'),
    path('uoiftlexia_comms.html', TemplateView.as_view(template_name='uoiftlexia_comms.html'), name='customer_portal'),
    path('genolax.html', TemplateView.as_view(template_name='genolax.html'), name='business_admin'),
    path('uftopia_.html', TemplateView.as_view(template_name='uftopia_.html'), name='business_dashboard_v1'),
    path('opdex.ordinates.html', TemplateView.as_view(template_name='opdex.ordinates.html'), name='business_dashboard_v2'),
    path('udvb.html', TemplateView.as_view(template_name='udvb.html'), name='index_alt'),

    # New unified dashboard routes
    path('dashboard/customer/', TemplateView.as_view(template_name='dashboard_customer.html'), name='dashboard_customer'),
    path('dashboard/provider/', TemplateView.as_view(template_name='dashboard_provider.html'), name='dashboard_provider'),
    path('dashboard/admin/', TemplateView.as_view(template_name='dashboard_admin.html'), name='dashboard_admin'),
    path('dashboard_customer.html', TemplateView.as_view(template_name='dashboard_customer.html')),
    path('dashboard_provider.html', TemplateView.as_view(template_name='dashboard_provider.html')),
    path('dashboard_admin.html', TemplateView.as_view(template_name='dashboard_admin.html')),
]

# Serve static files during development
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.BASE_DIR / 'floral' / 'USSR.html')
    urlpatterns += static('/main/', document_root=settings.BASE_DIR / 'main')
