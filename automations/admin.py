from django.contrib import admin
from .models import MessageTemplate, AutomationRule


@admin.register(MessageTemplate)
class MessageTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'company', 'template_type', 'is_active', 'version', 'updated_at']
    list_filter = ['template_type', 'is_active', 'company']
    search_fields = ['name', 'content']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(AutomationRule)
class AutomationRuleAdmin(admin.ModelAdmin):
    list_display = ['name', 'company', 'trigger', 'is_active', 'created_at']
    list_filter = ['trigger', 'is_active', 'company']
    search_fields = ['name']