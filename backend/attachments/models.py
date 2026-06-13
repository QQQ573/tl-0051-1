from django.db import models
from django.conf import settings
from allocations.models import AllocationOrder


class Attachment(models.Model):
    allocation = models.ForeignKey(
        AllocationOrder,
        on_delete=models.CASCADE,
        related_name='attachments',
        verbose_name='调拨单',
        null=True,
        blank=True,
    )
    file_name = models.CharField('文件名', max_length=255)
    object_name = models.CharField('MinIO对象名', max_length=500)
    content_type = models.CharField('MIME类型', max_length=100, blank=True)
    size = models.BigIntegerField('文件大小(字节)', default=0)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='uploaded_attachments',
        verbose_name='上传人',
    )
    uploaded_at = models.DateTimeField('上传时间', auto_now_add=True)

    class Meta:
        verbose_name = '附件'
        verbose_name_plural = '附件'
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.file_name
