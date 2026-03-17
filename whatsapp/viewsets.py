from rest_framework import viewsets, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from whatsapp.models import Contact
from whatsapp.serializers import ContactSerializer


class ContactViewSet(viewsets.ModelViewSet):
    """
    API de contatos.
    O n8n usa para buscar e criar contatos.

    list:    GET /api/contacts/?phone=5511987654321
    create:  POST /api/contacts/
    detail:  GET /api/contacts/{id}/
    update:  PATCH /api/contacts/{id}/
    """
    serializer_class = ContactSerializer
    permission_classes = [AllowAny]
    filterset_fields = ['phone', 'whatsapp_id']

    def get_queryset(self):
        company_id = self.request.headers.get('X-Company-Id')

        if company_id:
            return Contact.objects.filter(company_id=company_id)

        return Contact.objects.none()