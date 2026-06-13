import uuid
from rest_framework import viewsets, status, parsers
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.utils import timezone
from .models import Attachment
from .serializers import AttachmentSerializer, AttachmentUploadSerializer
from .utils import upload_file_object, generate_presigned_url


class AttachmentViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Attachment.objects.all()
    serializer_class = AttachmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        allocation_id = self.request.query_params.get('allocation')
        if allocation_id:
            queryset = queryset.filter(allocation_id=allocation_id)
        return queryset

    @action(
        detail=False,
        methods=['post'],
        parser_classes=[parsers.MultiPartParser, parsers.FormParser],
        serializer_class=AttachmentUploadSerializer,
    )
    def upload(self, request):
        serializer = AttachmentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        uploaded_file = serializer.validated_data['file']
        allocation_id = serializer.validated_data.get('allocation')

        ext = uploaded_file.name.split('.')[-1] if '.' in uploaded_file.name else ''
        object_name = f"{timezone.now().strftime('%Y/%m/%d')}/{uuid.uuid4().hex}"
        if ext:
            object_name += f'.{ext}'

        upload_file_object(
            object_name,
            uploaded_file,
            uploaded_file.size,
            uploaded_file.content_type or 'application/octet-stream',
        )

        attachment = Attachment.objects.create(
            allocation_id=allocation_id,
            file_name=uploaded_file.name,
            object_name=object_name,
            content_type=uploaded_file.content_type or '',
            size=uploaded_file.size,
            uploaded_by=request.user,
        )

        return Response(
            AttachmentSerializer(attachment).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        attachment = self.get_object()
        try:
            url = generate_presigned_url(attachment.object_name)
            return Response({'download_url': url, 'file_name': attachment.file_name})
        except Exception as e:
            return Response(
                {'detail': f'生成签名URL失败: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
