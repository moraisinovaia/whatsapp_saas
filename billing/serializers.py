from rest_framework import serializers

from billing.models import AsaasCustomer, Charge


class AsaasCustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = AsaasCustomer
        fields = [
            'id',
            'company',
            'contact',
            'asaas_customer_id',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ChargeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Charge
        fields = [
            'id',
            'company',
            'contact',
            'asaas_customer',
            'external_id',
            'description',
            'amount',
            'due_date',
            'status',
            'payment_link',
            'invoice_url',
            'raw_payload_json',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']