from rest_framework import serializers
from .models import GPSTrackPoint


class GPSTrackPointSerializer(serializers.ModelSerializer):
    class Meta:
        model = GPSTrackPoint
        fields = ['id', 'allocation', 'latitude', 'longitude', 'timestamp', 'speed', 'temperature', 'remark']
        read_only_fields = ['id', 'timestamp']


class GPSTrackPointCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = GPSTrackPoint
        fields = ['allocation', 'latitude', 'longitude', 'speed', 'temperature', 'remark']

    def validate_allocation(self, value):
        if value.status != 'in_transit':
            raise serializers.ValidationError('只有在途状态的调拨单可以录入GPS轨迹')
        return value
