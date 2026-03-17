from django.db import IntegrityError, transaction
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from audit.models import WebhookEvent
from audit.serializers import WebhookEventSerializer


class WebhookEventViewSet(viewsets.ModelViewSet):
    """
    API de log de webhooks.
    Todos os fluxos do n8n logam eventos aqui para auditoria.

    create: POST /api/webhook-events/
    list:   GET /api/webhook-events/
    """
    serializer_class = WebhookEventSerializer
    permission_classes = [AllowAny]
    filterset_fields = ['source', 'event_type', 'processed']

    def get_queryset(self):
        company_id = self.request.headers.get('X-Company-Id')
        if company_id:
            return WebhookEvent.objects.filter(company_id=company_id)
        return WebhookEvent.objects.none()

    def create(self, request, *args, **kwargs):
        company_id = request.headers.get('X-Company-Id')
        source = request.data.get('source')
        external_event_id = request.data.get('external_event_id')

        if not source or not external_event_id:
            return super().create(request, *args, **kwargs)

        lookup = {
            'source': source,
            'external_event_id': external_event_id,
        }

        if company_id:
            lookup['company_id'] = company_id

        existing = WebhookEvent.objects.filter(**lookup).first()
        if existing:
            serializer = self.get_serializer(existing)
            return Response(
                {
                    'success': True,
                    'created': False,
                    'status': 'already_received',
                    'idempotent_reused': True,
                    'event': serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                instance = serializer.save()
        except IntegrityError:
            existing = WebhookEvent.objects.filter(**lookup).first()
            if existing:
                serializer = self.get_serializer(existing)
                return Response(
                    {
                        'success': True,
                        'created': False,
                        'status': 'already_received',
                        'idempotent_reused': True,
                        'event': serializer.data,
                    },
                    status=status.HTTP_200_OK,
                )
            raise

        output_serializer = self.get_serializer(instance)
        headers = self.get_success_headers(output_serializer.data)
        return Response(
            {
                'success': True,
                'created': True,
                'status': 'received',
                'idempotent_reused': False,
                'event': output_serializer.data,
            },
            status=status.HTTP_201_CREATED,
            headers=headers,
        )