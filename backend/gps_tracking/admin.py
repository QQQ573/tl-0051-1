from django.contrib import admin
from .models import GPSTrackPoint


@admin.register(GPSTrackPoint)
class GPSTrackPointAdmin(admin.ModelAdmin):