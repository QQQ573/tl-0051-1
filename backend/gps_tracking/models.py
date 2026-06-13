from django.db import models
from allocations.models import AllocationOrder


class GPSTrackPoint(models.Model):
    allocation = models.ForeignKey(
        AllocationOrder,
        on_delete=models.CASCADE,
        related_name='gps_points',
        verbose_name='调拨单'
    )
    latitude = models.DecimalField('纬度', max_digits=10, decimal_places=6)
    longitude = models.DecimalField('经度', max_digits=10, decimal_places=6)
    timestamp = models.DateTimeField('时间戳', auto_now_add=True)
    speed = models.FloatField('速度(km/h)', null=True, blank=True)
    temperature = models.FloatField('温度(°C)', null=True, blank=True)
    remark = models.CharField('备注', max_length=255, blank=True)

    class Meta:
        verbose_name = 'GPS轨迹点'
        verbose_name_plural = 'GPS轨迹点'
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.allocation.order_no} - {self.timestamp}'
