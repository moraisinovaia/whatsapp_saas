from rest_framework import serializers

from audit.models import WebhookEvent


class WebhookEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebhookEvent
        fields = [
            'id',
            'company',
            'source',
            'event_type',
            'external_event_id',
            'payload_json',
            'processed',
            'processed_at',
            'error_message',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']