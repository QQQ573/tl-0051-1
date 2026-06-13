from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from django.utils import timezone
from .models import Warehouse, SKU, SKUBatch, AllocationOrder, AllocationItem, AllocationStatus
from .serializers import (
    WarehouseSerializer, SKUSerializer, SKUBatchSerializer,
    AllocationOrderSerializer, AllocationOrderDetailSerializer,
    AllocationApproveSerializer
)
from accounts.models import Role


class WarehouseViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Warehouse.objects.all()
    serializer_class = WarehouseSerializer
    permission_classes = [IsAuthenticated]


class SKUViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SKU.objects.all()
    serializer_class = SKUSerializer
    permission_classes = [IsAuthenticated]


class SKUBatchViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SKUBatch.objects.all()
    serializer_class = SKUBatchSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        warehouse = self.request.query_params.get('warehouse')
        sku = self.request.query_params.get('sku')
        if warehouse:
            queryset = queryset.filter(warehouse_id=warehouse)
        if sku:
            queryset = queryset.filter(sku_id=sku)
        return queryset


class AllocationOrderViewSet(viewsets.ModelViewSet):
    queryset = AllocationOrder.objects.all()
    serializer_class = AllocationOrderSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status', 'brand', 'from_warehouse', 'to_warehouse']
    search_fields = ['order_no', 'title']
    ordering_fields = ['created_at', 'updated_at']

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return AllocationOrderDetailSerializer
        return AllocationOrderSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role == Role.BRAND_PURCHASER and user.brand:
            queryset = queryset.filter(brand=user.brand)
        return queryset

    def perform_create(self, serializer):
        serializer.save()

    @action(detail=True, methods=['post'], serializer_class=AllocationApproveSerializer)
    @transaction.atomic
    def submit(self, request, pk=None):
        allocation = self.get_object()
        serializer = AllocationApproveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if allocation.version != serializer.validated_data['version']:
            return Response(
                {'detail': '并发修改冲突', 'current_version': allocation.version},
                status=status.HTTP_409_CONFLICT
            )

        if allocation.status != AllocationStatus.DRAFT:
            return Response(
                {'detail': '只有草稿状态可以提交'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if request.user.role not in [Role.CENTRAL_KITCHEN, Role.BRAND_PURCHASER]:
            return Response(
                {'detail': '无权限操作'},
                status=status.HTTP_403_FORBIDDEN
            )

        allocation.status = AllocationStatus.PENDING_BRAND
        allocation.version += 1
        allocation.save()

        return Response(AllocationOrderDetailSerializer(allocation).data)

    @action(detail=True, methods=['post'], serializer_class=AllocationApproveSerializer)
    @transaction.atomic
    def brand_approve(self, request, pk=None):
        allocation = self.get_object()
        serializer = AllocationApproveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if allocation.version != serializer.validated_data['version']:
            return Response(
                {'detail': '并发修改冲突', 'current_version': allocation.version},
                status=status.HTTP_409_CONFLICT
            )

        if allocation.status != AllocationStatus.PENDING_BRAND:
            return Response(
                {'detail': '只有待品牌确认状态可以操作'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if request.user.role != Role.BRAND_PURCHASER:
            return Response(
                {'detail': '无权限操作'},
                status=status.HTTP_403_FORBIDDEN
            )

        if request.user.brand and allocation.brand_id != request.user.brand_id:
            return Response(
                {'detail': '只能确认本品牌的调拨单'},
                status=status.HTTP_403_FORBIDDEN
            )

        allocation.status = AllocationStatus.PENDING_OUTBOUND
        allocation.brand_confirm_by = request.user
        allocation.brand_confirm_at = timezone.now()
        allocation.version += 1
        allocation.save()

        return Response(AllocationOrderDetailSerializer(allocation).data)

    @action(detail=True, methods=['post'], serializer_class=AllocationApproveSerializer)
    @transaction.atomic
    def reject(self, request, pk=None):
        allocation = self.get_object()
        serializer = AllocationApproveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if allocation.version != serializer.validated_data['version']:
            return Response(
                {'detail': '并发修改冲突', 'current_version': allocation.version},
                status=status.HTTP_409_CONFLICT
            )

        if allocation.status not in [AllocationStatus.PENDING_BRAND, AllocationStatus.PENDING_OUTBOUND]:
            return Response(
                {'detail': '当前状态不可驳回'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if request.user.role not in [Role.BRAND_PURCHASER, Role.CENTRAL_KITCHEN]:
            return Response(
                {'detail': '无权限操作'},
                status=status.HTTP_403_FORBIDDEN
            )

        allocation.status = AllocationStatus.REJECTED
        allocation.reject_reason = serializer.validated_data.get('reject_reason', '')
        allocation.rejected_by = request.user
        allocation.rejected_at = timezone.now()
        allocation.version += 1
        allocation.save()

        return Response(AllocationOrderDetailSerializer(allocation).data)

    @action(detail=True, methods=['post'], serializer_class=AllocationApproveSerializer)
    @transaction.atomic
    def outbound(self, request, pk=None):
        allocation = self.get_object()
        serializer = AllocationApproveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if allocation.version != serializer.validated_data['version']:
            return Response(
                {'detail': '并发修改冲突', 'current_version': allocation.version},
                status=status.HTTP_409_CONFLICT
            )

        if allocation.status != AllocationStatus.PENDING_OUTBOUND:
            return Response(
                {'detail': '只有待出库状态可以出库'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if request.user.role != Role.CENTRAL_KITCHEN:
            return Response(
                {'detail': '无权限操作'},
                status=status.HTTP_403_FORBIDDEN
            )

        allocation.status = AllocationStatus.IN_TRANSIT
        allocation.outbound_by = request.user
        allocation.outbound_at = timezone.now()
        allocation.last_gps_update = timezone.now()
        allocation.version += 1
        allocation.save()

        return Response(AllocationOrderDetailSerializer(allocation).data)

    @action(detail=True, methods=['post'], serializer_class=AllocationApproveSerializer)
    @transaction.atomic
    def deliver(self, request, pk=None):
        allocation = self.get_object()
        serializer = AllocationApproveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if allocation.version != serializer.validated_data['version']:
            return Response(
                {'detail': '并发修改冲突', 'current_version': allocation.version},
                status=status.HTTP_409_CONFLICT
            )

        if allocation.status != AllocationStatus.IN_TRANSIT:
            return Response(
                {'detail': '只有在途状态可以签收'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if request.user.role != Role.LOGISTICS:
            return Response(
                {'detail': '无权限操作'},
                status=status.HTTP_403_FORBIDDEN
            )

        allocation.status = AllocationStatus.DELIVERED
        allocation.delivered_by = request.user
        allocation.delivered_at = timezone.now()
        allocation.version += 1
        allocation.save()

        return Response(AllocationOrderDetailSerializer(allocation).data)
