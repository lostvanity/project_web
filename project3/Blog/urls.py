"""
URL configuration for the Blog project.
"""
from django.contrib import admin
from django.urls import include, path

from blogs import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('signup/', views.signup, name='signup'),
    path('', include('django.contrib.auth.urls')),
    path('', include('blogs.urls')),
]
