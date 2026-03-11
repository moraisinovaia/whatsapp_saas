from django.contrib import admin
from .models import Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'cnpj', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['name', 'cnpj']
    prepopulated_fields = {'slug': ('name',)}