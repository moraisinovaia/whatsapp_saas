from django.contrib import admin
from .models import AsaasCustomer, Charge


@admin.register(AsaasCustomer)
class AsaasCustomerAdmin(admin.ModelAdmin):
    list_display = ['contact', 'company', 'asaas_customer_id', 'created_at']
    list_filter = ['company']


@admin.register(Charge)
class ChargeAdmin(admin.ModelAdmin):
    list_display = ['contact', 'company', 'amount', 'due_date', 'status', 'created_at']
    list_filter = ['status', 'company']
    search_fields = ['description', 'external_id']