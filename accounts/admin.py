from django.contrib import admin
from .models import CompanyUser


@admin.register(CompanyUser)
class CompanyUserAdmin(admin.ModelAdmin):
    list_display = ['user', 'company', 'role', 'created_at']
    list_filter = ['role', 'company']
    search_fields = ['user__username', 'user__email', 'company__name']