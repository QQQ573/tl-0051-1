from django.contrib import admin
from .models import Attachment


@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ['id', 'file_name', 'allocation', 'uploaded_by', 'uploaded_at', 'size']
    list_filter = ['uploaded_at']
    search_fields = ['file_name']
    raw_id_fields = ['allocation', 'uploaded_by']
