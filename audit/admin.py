from django.contrib import admin
from .models import WebhookEvent, AuditLog


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    list_display = ['source', 'event_type', 'company', 'processed', 'created_at']
    list_filter = ['source', 'processed', 'company']
    search_fields = ['event_type', 'external_event_id']
    readonly_fields = ['payload_json', 'created_at']


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['action', 'entity_type', 'entity_id', 'company', 'user', 'created_at']
    list_filter = ['action', 'entity_type', 'company']
    readonly_fields = ['metadata_json', 'created_at']