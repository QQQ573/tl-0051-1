from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import GPSTrackPointViewSet

router = DefaultRouter()
router.register('points', GPSTrackPointViewSet, basename='gps-track-point')

urlpatterns = [
    path('', include(router.urls)),
]
