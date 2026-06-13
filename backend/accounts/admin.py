from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Brand


class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('扩展信息', {'fields': ('role', 'phone', 'brand')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('扩展信息', {'fields': ('role', 'phone', 'brand')}),
    )
    list_display = ['username', 'email', 'role', 'brand', 'is_staff']
    list_filter = ['role', 'brand', 'is_staff']


admin.site.register(User, CustomUserAdmin)
admin.site.register(Brand)
