from django.contrib import admin
from .models import WhatsAppAccount, Contact, Conversation, Message


@admin.register(WhatsAppAccount)
class WhatsAppAccountAdmin(admin.ModelAdmin):
    list_display = ['company', 'display_phone', 'phone_number_id', 'is_active', 'created_at']
    list_filter = ['is_active', 'company']


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone', 'company', 'created_at']
    search_fields = ['name', 'phone']
    list_filter = ['company']


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ['contact', 'company', 'status', 'last_message_at', 'created_at']
    list_filter = ['status', 'company']


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['contact', 'direction', 'message_type', 'status', 'created_at']
    list_filter = ['direction', 'status', 'message_type', 'company']
    search_fields = ['content']