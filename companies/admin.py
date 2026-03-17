from django.contrib import admin
from .models import Company, CompanyUser


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'cnpj', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['name', 'cnpj']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(CompanyUser)
class CompanyUserAdmin(admin.ModelAdmin):
    list_display = ['user', 'company', 'role', 'created_at']
    list_filter = ['role', 'company']
    search_fields = ['user__username', 'user__email', 'company__name']