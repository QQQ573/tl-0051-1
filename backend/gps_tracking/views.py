from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.utils import timezone
from django.db import transaction
from datetime import timedelta
import random
from .models import GPSTrackPoint
from .serializers import GPSTrackPointSerializer, GPSTrackPointCreateSerializer
from accounts.models import Role
from allocations.models import AllocationStatus


class GPSTrackPointViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = GPSTrackPoint.objects.all()
    serializer_class = GPSTrackPointSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        allocation_id = self.request.query_params.get('allocation')
        if allocation_id:
            queryset = queryset.filter(allocation_id=allocation_id)
        return queryset

    @action(detail=False, methods=['post'], serializer_class=GPSTrackPointCreateSerializer)
    def add_point(self, request):
        serializer = GPSTrackPointCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if request.user.role != Role.LOGISTICS:
            return Response(
                {'detail': '无权限操作'},
                status=status.HTTP_403_FORBIDDEN
            )

        point = serializer.save()

        allocation = point.allocation
        allocation.last_gps_update = timezone.now()
        allocation.save(update_fields=['last_gps_update', 'updated_at'])

        return Response(
            GPSTrackPointSerializer(point).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=['post'])
    def mock_route(self, request):
        if request.user.role != Role.LOGISTICS:
            return Response(
                {'detail': '无权限操作'},
                status=status.HTTP_403_FORBIDDEN
            )

        allocation_id = request.data.get('allocation')
        if not allocation_id:
            return Response(
                {'detail': 'allocation 参数必填'},
                status=status.HTTP_400_BAD_REQUEST
            )

        from allocations.models import AllocationOrder
        try:
            allocation = AllocationOrder.objects.get(id=allocation_id)
        except AllocationOrder.DoesNotExist:
            return Response(
                {'detail': '调拨单不存在'},
                status=status.HTTP_404_NOT_FOUND
            )

        if allocation.status != AllocationStatus.IN_TRANSIT:
            return Response(
                {'detail': '只能在在途状态生成Mock轨迹'},
                status=status.HTTP_400_BAD_REQUEST
            )

        num_points = request.data.get('num_points', 10)
        start_lat = request.data.get('start_lat', 31.2304)
        start_lng = request.data.get('start_lng', 121.4737)
        end_lat = request.data.get('end_lat', 31.2304 + 0.5)
        end_lng = request.data.get('end_lng', 121.4737 + 0.5)

        num_points = min(max(int(num_points), 1), 100)

        created_points = []

        with transaction.atomic():
            base_time = timezone.now() - timedelta(hours=num_points // 2)

            for i in range(num_points):
                progress = i / (num_points - 1) if num_points > 1 else 0

                lat = start_lat + (end_lat - start_lat) * progress + random.uniform(-0.01, 0.01)
                lng = start_lng + (end_lng - start_lng) * progress + random.uniform(-0.01, 0.01)

                point = GPSTrackPoint.objects.create(
                    allocation=allocation,
                    latitude=lat,
                    longitude=lng,
                    speed=random.uniform(40, 80),
                    temperature=random.uniform(-5, -18),
                    remark=f'Mock轨迹点 {i + 1}/{num_points}',
                )
                created_points.append(point)

            allocation.last_gps_update = timezone.now()
            allocation.save(update_fields=['last_gps_update', 'updated_at'])

        return Response({
            'message': f'成功生成 {len(created_points)} 个Mock轨迹点',
            'points': GPSTrackPointSerializer(created_points, many=True).data,
            'allocation_id': allocation_id,
            'order_no': allocation.order_no,
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'], url_path='by-allocation/(?P<allocation_id>[^/.]+)')
    def by_allocation(self, request, allocation_id=None):
        points = GPSTrackPoint.objects.filter(
            allocation_id=allocation_id
        ).order_by('timestamp')
        serializer = self.get_serializer(points, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def latest(self, request):
        allocation_id = request.query_params.get('allocation')
        if not allocation_id:
            return Response(
                {'detail': 'allocation 参数必填'},
                status=status.HTTP_400_BAD_REQUEST
            )

        point = GPSTrackPoint.objects.filter(
            allocation_id=allocation_id
        ).order_by('-timestamp').first()

        if not point:
            return Response(
                {'detail': '暂无GPS轨迹数据'},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(GPSTrackPointSerializer(point).data)
