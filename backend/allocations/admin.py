from django.contrib import admin
from .models import Warehouse, SKU, SKUBatch, AllocationOrder, AllocationItem


class AllocationItemInline(admin.TabularInline):
    model = AllocationItem
    extra = 1


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'is_central']
    search_fields = ['name', 'code']


@admin.register(SKU)
class SKUAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'unit']
    search_fields = ['name', 'code']


@admin.register(SKUBatch)
class SKUBatchAdmin(admin.ModelAdmin):
    list_display = ['sku', 'batch_no', 'warehouse', 'quantity', 'production_date', 'expiry_date']
    list_filter = ['warehouse', 'production_date']
    search_fields = ['batch_no', 'sku__name', 'sku__code']


@admin.register(AllocationOrder)
class AllocationOrderAdmin(admin.ModelAdmin):
    list_display = ['order_no', 'title', 'brand', 'from_warehouse', 'to_warehouse', 'status', 'created_at', 'version']
    list_filter = ['status', 'brand', 'from_warehouse', 'to_warehouse', 'created_at']
    search_fields = ['order_no', 'title']
    inlines = [AllocationItemInline]
    readonly_fields = ['order_no', 'version', 'created_at', 'updated_at']
