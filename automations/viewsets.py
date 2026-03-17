from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from automations.models import MessageTemplate
from automations.serializers import MessageTemplateSerializer


class MessageTemplateViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API dos templates de mensagem.
    O n8n usa para buscar templates pelo slug.

    list:   GET /api/templates/
    detail: GET /api/templates/{slug}/
    """
    serializer_class = MessageTemplateSerializer
    permission_classes = [AllowAny]
    lookup_field = 'slug'

    def get_queryset(self):
        company_id = self.request.headers.get('X-Company-Id')

        if company_id:
            return MessageTemplate.objects.filter(
                company_id=company_id,
                is_active=True,
            )

        return MessageTemplate.objects.none()