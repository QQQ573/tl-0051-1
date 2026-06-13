from django.db import models
from django.conf import settings
from accounts.models import Brand


class Warehouse(models.Model):
    name = models.CharField('仓库名称', max_length=100)
    code = models.CharField('仓库编码', max_length=50, unique=True)
    address = models.CharField('地址', max_length=255, blank=True)
    is_central = models.BooleanField('是否央厨仓', default=False)

    class Meta:
        verbose_name = '仓库'
        verbose_name_plural = '仓库'

    def __str__(self):
        return self.name


class SKU(models.Model):
    name = models.CharField('商品名称', max_length=100)
    code = models.CharField('SKU编码', max_length=50, unique=True)
    unit = models.CharField('单位', max_length=20, default='kg')
    specification = models.CharField('规格', max_length=100, blank=True)

    class Meta:
        verbose_name = 'SKU'
        verbose_name_plural = 'SKU'

    def __str__(self):
        return f'{self.name} ({self.code})'


class SKUBatch(models.Model):
    sku = models.ForeignKey(SKU, on_delete=models.CASCADE, related_name='batches', verbose_name='SKU')
    batch_no = models.CharField('批次号', max_length=100)
    production_date = models.DateField('生产日期')
    expiry_date = models.DateField('保质期至')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='batches', verbose_name='仓库')
    quantity = models.DecimalField('库存数量', max_digits=12, decimal_places=2, default=0)

    class Meta:
        verbose_name = 'SKU批次'
        verbose_name_plural = 'SKU批次'
        unique_together = ['sku', 'batch_no', 'warehouse']

    def __str__(self):
        return f'{self.sku.code} - {self.batch_no}'


class AllocationStatus(models.TextChoices):
    DRAFT = 'draft', '草稿'
    PENDING_BRAND = 'pending_brand', '待品牌确认'
    PENDING_OUTBOUND = 'pending_outbound', '待出库'
    IN_TRANSIT = 'in_transit', '在途'
    DELIVERED = 'delivered', '已签收'
    REJECTED = 'rejected', '驳回'


class AllocationOrder(models.Model):
    order_no = models.CharField('调拨单号', max_length=50, unique=True)
    title = models.CharField('标题', max_length=200)
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT, related_name='allocations', verbose_name='品牌')
    from_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='out_allocations', verbose_name='调出仓库')
    to_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='in_allocations', verbose_name='调入仓库')
    status = models.CharField('状态', max_length=20, choices=AllocationStatus.choices, default=AllocationStatus.DRAFT)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='created_allocations', verbose_name='创建人')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    version = models.IntegerField('版本号', default=1)
    remark = models.TextField('备注', blank=True)
    brand_confirm_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='confirmed_allocations', verbose_name='品牌确认人')
    brand_confirm_at = models.DateTimeField('品牌确认时间', null=True, blank=True)
    outbound_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='outbound_allocations', verbose_name='出库人')
    outbound_at = models.DateTimeField('出库时间', null=True, blank=True)
    delivered_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='delivered_allocations', verbose_name='签收人')
    delivered_at = models.DateTimeField('签收时间', null=True, blank=True)
    reject_reason = models.TextField('驳回原因', blank=True)
    rejected_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='rejected_allocations', verbose_name='驳回人')
    rejected_at = models.DateTimeField('驳回时间', null=True, blank=True)
    last_gps_update = models.DateTimeField('最后GPS更新时间', null=True, blank=True)

    class Meta:
        verbose_name = '调拨单'
        verbose_name_plural = '调拨单'
        ordering = ['-created_at']

    def __str__(self):
        return self.order_no

    def has_active_allocation_for_sku_batch(self, sku_batch):
        return self.items.filter(
            sku_batch=sku_batch
        ).exists() and self.status in [
            AllocationStatus.DRAFT,
            AllocationStatus.PENDING_BRAND,
            AllocationStatus.PENDING_OUTBOUND,
            AllocationStatus.IN_TRANSIT,
        ]


class AllocationItem(models.Model):
    allocation = models.ForeignKey(AllocationOrder, on_delete=models.CASCADE, related_name='items', verbose_name='调拨单')
    sku = models.ForeignKey(SKU, on_delete=models.PROTECT, related_name='allocation_items', verbose_name='SKU')
    sku_batch = models.ForeignKey(SKUBatch, on_delete=models.PROTECT, related_name='allocation_items', verbose_name='批次')
    quantity = models.DecimalField('调拨数量', max_digits=12, decimal_places=2)
    unit_price = models.DecimalField('单价', max_digits=10, decimal_places=2, default=0)

    class Meta:
        verbose_name = '调拨明细'
        verbose_name_plural = '调拨明细'

    def __str__(self):
        return f'{self.allocation.order_no} - {self.sku.code}'
