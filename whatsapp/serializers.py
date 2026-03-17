from rest_framework import serializers

from whatsapp.models import Contact, Message


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = [
            'id',
            'company',
            'name',
            'phone',
            'whatsapp_id',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class WhatsAppSendMessageSerializer(serializers.Serializer):
    company_id = serializers.IntegerField()
    contact_id = serializers.IntegerField()
    message = serializers.CharField()


class MessageContextSerializer(serializers.ModelSerializer):
    company_id = serializers.SerializerMethodField()
    contact_id = serializers.SerializerMethodField()
    contact_name = serializers.SerializerMethodField()
    contact_phone = serializers.SerializerMethodField()
    contact_whatsapp_id = serializers.SerializerMethodField()
    conversation_id = serializers.SerializerMethodField()
    conversation_mode = serializers.SerializerMethodField()
    conversation_status = serializers.SerializerMethodField()
    message_id = serializers.SerializerMethodField()
    message_content = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            'message_id',
            'company_id',
            'contact_id',
            'contact_name',
            'contact_phone',
            'contact_whatsapp_id',
            'conversation_id',
            'conversation_mode',
            'conversation_status',
            'message_content',
            'message_type',
            'direction',
            'source',
            'sender_type',
            'status',
            'provider_message_id',
            'created_at',
        ]

    def get_company_id(self, obj):
        return obj.company_id

    def get_contact_id(self, obj):
        return obj.contact_id

    def get_contact_name(self, obj):
        return obj.contact.name if obj.contact else ''

    def get_contact_phone(self, obj):
        return obj.contact.phone if obj.contact else ''

    def get_contact_whatsapp_id(self, obj):
        return obj.contact.whatsapp_id if obj.contact else ''

    def get_conversation_id(self, obj):
        return obj.conversation_id

    def get_conversation_mode(self, obj):
        return obj.conversation.mode if obj.conversation else ''

    def get_conversation_status(self, obj):
        return obj.conversation.status if obj.conversation else ''

    def get_message_id(self, obj):
        return obj.id

    def get_message_content(self, obj):
        return obj.content


class RecentMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = [
            'id',
            'content',
            'direction',
            'sender_type',
            'created_at',
        ]