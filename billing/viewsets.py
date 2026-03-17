from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from billing.models import AsaasCustomer, Charge
from billing.serializers import AsaasCustomerSerializer, ChargeSerializer


class AsaasCustomerViewSet(viewsets.ModelViewSet):
    """
    API de clientes Asaas.
    O n8n usa para criar/buscar clientes no espelho local.
    """
    serializer_class = AsaasCustomerSerializer
    permission_classes = [AllowAny]
    filterset_fields = ['contact', 'asaas_customer_id']

    def get_queryset(self):
        company_id = self.request.headers.get('X-Company-Id')
        if company_id:
            return AsaasCustomer.objects.filter(company_id=company_id)
        return AsaasCustomer.objects.none()


class ChargeViewSet(viewsets.ModelViewSet):
    """
    API de cobranças.
    O n8n usa para registrar cobranças e buscar inadimplentes.

    list:    GET /api/charges/
    create:  POST /api/charges/
    detail:  GET /api/charges/{id}/
    custom:  GET /api/charges/inadimplentes/
    """
    serializer_class = ChargeSerializer
    permission_classes = [AllowAny]
    filterset_fields = ['status', 'contact', 'external_id']

    def get_queryset(self):
        company_id = self.request.headers.get('X-Company-Id')
        if company_id:
            return Charge.objects.filter(company_id=company_id)
        return Charge.objects.none()

    @action(detail=False, methods=['get'])
    def inadimplentes(self, request):
        """
        GET /api/charges/inadimplentes/
        O CRON do n8n chama todo dia para saber quem cobrar.
        """
        qs = self.get_queryset().filter(status='overdue')
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)