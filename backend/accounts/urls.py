from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, BrandViewSet, login_view, current_user_view

router = DefaultRouter()
router.register('users', UserViewSet)
router.register('brands', BrandViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('login/', login_view, name='login'),
    path('me/', current_user_view, name='current_user'),
]
