from rest_framework import serializers
from django.db import transaction
from django.utils import timezone
from .models import Warehouse, SKU, SKUBatch, AllocationOrder, AllocationItem, AllocationStatus
from accounts.serializers import UserSerializer, BrandSerializer


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = ['id', 'name', 'code', 'address', 'is_central']


class SKUSerializer(serializers.ModelSerializer):
    class Meta:
        model = SKU
        fields = ['id', 'name', 'code', 'unit', 'specification']


class SKUBatchSerializer(serializers.ModelSerializer):
    sku_name = serializers.CharField(source='sku.name', read_only=True)
    sku_code = serializers.CharField(source='sku.code', read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)

    class Meta:
        model = SKUBatch
        fields = ['id', 'sku', 'sku_name', 'sku_code', 'batch_no', 'production_date', 'expiry_date', 'warehouse', 'warehouse_name', 'quantity']


class AllocationItemSerializer(serializers.ModelSerializer):
    sku_name = serializers.CharField(source='sku.name', read_only=True)
    sku_code = serializers.CharField(source='sku.code', read_only=True)
    batch_no = serializers.CharField(source='sku_batch.batch_no', read_only=True)

    class Meta:
        model = AllocationItem
        fields = ['id', 'sku', 'sku_name', 'sku_code', 'sku_batch', 'batch_no', 'quantity', 'unit_price']


class AllocationOrderSerializer(serializers.ModelSerializer):
    items = AllocationItemSerializer(many=True, required=False)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    brand_name = serializers.CharField(source='brand.name', read_only=True)
    from_warehouse_name = serializers.CharField(source='from_warehouse.name', read_only=True)
    to_warehouse_name = serializers.CharField(source='to_warehouse.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)

    class Meta:
        model = AllocationOrder
        fields = [
            'id', 'order_no', 'title', 'brand', 'brand_name',
            'from_warehouse', 'from_warehouse_name',
            'to_warehouse', 'to_warehouse_name',
            'status', 'status_display', 'created_by', 'created_by_name',
            'created_at', 'updated_at', 'version', 'remark',
            'brand_confirm_by', 'brand_confirm_at',
            'outbound_by', 'outbound_at',
            'delivered_by', 'delivered_at',
            'reject_reason', 'rejected_by', 'rejected_at',
            'last_gps_update', 'items'
        ]
        read_only_fields = ['order_no', 'status', 'created_by', 'created_at', 'updated_at', 'version', 'last_gps_update']

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError('调拨明细不能为空')
        return items

    def _check_duplicate_active_allocation(self, items, from_warehouse, exclude_order_id=None):
        sku_batch_ids = [item['sku_batch'].id for item in items]
        active_allocations = AllocationOrder.objects.filter(
            status__in=[
                AllocationStatus.DRAFT,
                AllocationStatus.PENDING_BRAND,
                AllocationStatus.PENDING_OUTBOUND,
                AllocationStatus.IN_TRANSIT,
            ],
            from_warehouse=from_warehouse,
            items__sku_batch_id__in=sku_batch_ids
        ).distinct()
        if exclude_order_id:
            active_allocations = active_allocations.exclude(id=exclude_order_id)
        if active_allocations.exists():
            order_nos = list(active_allocations.values_list('order_no', flat=True))
            raise serializers.ValidationError(
                f'存在进行中的调拨单，禁止重复创建：{", ".join(order_nos)}'
            )

    @transaction.atomic
    def create(self, validated_data):
        items_data = validated_data.pop('items', [])
        user = self.context['request'].user
        validated_data['created_by'] = user
        validated_data['order_no'] = self._generate_order_no()

        from_warehouse = validated_data.get('from_warehouse')
        self._check_duplicate_active_allocation(items_data, from_warehouse)

        allocation = AllocationOrder.objects.create(**validated_data)

        for item_data in items_data:
            sku_batch = item_data['sku_batch']
            item_data['sku'] = sku_batch.sku
            AllocationItem.objects.create(allocation=allocation, **item_data)

        return allocation

    @transaction.atomic
    def update(self, instance, validated_data):
        if instance.status not in [AllocationStatus.DRAFT, AllocationStatus.REJECTED]:
            raise serializers.ValidationError('只有草稿或驳回状态的调拨单可以编辑')

        items_data = validated_data.pop('items', None)

        if 'version' in self.context['request'].data:
            client_version = self.context['request'].data.get('version')
            if instance.version != int(client_version):
                raise serializers.ValidationError({
                    'detail': '并发修改冲突，请刷新后重试',
                    'current_version': instance.version
                })

        from_warehouse = validated_data.get('from_warehouse', instance.from_warehouse)
        if items_data:
            self._check_duplicate_active_allocation(items_data, from_warehouse, exclude_order_id=instance.id)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.version += 1
        instance.save()

        if items_data is not None:
            instance.items.all().delete()
            for item_data in items_data:
                sku_batch = item_data['sku_batch']
                item_data['sku'] = sku_batch.sku
                AllocationItem.objects.create(allocation=instance, **item_data)

        return instance

    def _generate_order_no(self):
        date_str = timezone.now().strftime('%Y%m%d')
        prefix = f'DB{date_str}'
        last_order = AllocationOrder.objects.filter(order_no__startswith=prefix).order_by('-order_no').first()
        if last_order:
            seq = int(last_order.order_no[-4:]) + 1
        else:
            seq = 1
        return f'{prefix}{seq:04d}'


class AllocationOrderDetailSerializer(AllocationOrderSerializer):
    items = AllocationItemSerializer(many=True, read_only=True)


class StatusTransitionSerializer(serializers.Serializer):
    version = serializers.IntegerField(required=True)
    remark = serializers.CharField(required=False, allow_blank=True)
    reject_reason = serializers.CharField(required=False, allow_blank=True)


class AllocationApproveSerializer(serializers.Serializer):
    version = serializers.IntegerField(required=True)
    action = serializers.ChoiceField(choices=['submit', 'approve_brand', 'outbound', 'deliver', 'reject'])
    reject_reason = serializers.CharField(required=False, allow_blank=True, default='')
