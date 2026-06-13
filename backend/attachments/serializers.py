from rest_framework import serializers
from .models import Attachment


class AttachmentSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()
    uploaded_by_name = serializers.CharField(source='uploaded_by.username', read_only=True)

    class Meta:
        model = Attachment
        fields = [
            'id', 'allocation', 'file_name', 'object_name',
            'content_type', 'size', 'uploaded_by', 'uploaded_by_name',
            'uploaded_at', 'download_url'
        ]
        read_only_fields = ['id', 'object_name', 'uploaded_by', 'uploaded_at', 'download_url']

    def get_download_url(self, obj):
        from .utils import generate_presigned_url
        try:
            return generate_presigned_url(obj.object_name)
        except Exception:
            return ''


class AttachmentUploadSerializer(serializers.Serializer):
    allocation = serializers.IntegerField(required=False, allow_null=True)
    file = serializers.FileField()
