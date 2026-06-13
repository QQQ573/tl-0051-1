from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    WarehouseViewSet, SKUViewSet, SKUBatchViewSet, AllocationOrderViewSet
)

router = DefaultRouter()
router.register('warehouses', WarehouseViewSet)
router.register('skus', SKUViewSet)
router.register('sku-batches', SKUBatchViewSet)
router.register('orders', AllocationOrderViewSet, basename='allocation-order')

urlpatterns = [
    path('', include(router.urls)),
]
