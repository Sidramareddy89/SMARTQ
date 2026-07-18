from django.contrib import admin
from django.urls import path, include # Added 'include' here

urlpatterns = [
    path('admin/', admin.site.urls),
    path('articles/', include('Articles.urls')), # This points to the Articles folder
]