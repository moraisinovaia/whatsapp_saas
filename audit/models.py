from django.conf import settings
from django.db import models


class WebhookEvent(models.Model):
    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='webhook_events',
        verbose_name='Empresa',
    )

    source = models.CharField('Origem', max_length=50)

    event_type = models.CharField('Tipo do Evento', max_length=100)

    external_event_id = models.CharField(
        'ID Externo',
        max_length=255,
        blank=True,
        null=True,
        help_text='ID do evento no sistema de origem (ex: message_id do WhatsApp)'
    )

    payload_json = models.JSONField(
        'Payload',
        default=dict,
        help_text='Payload bruto recebido do webhook'
    )

    processed = models.BooleanField(
        'Processado',
        default=False,
        help_text='Indica se o evento já foi processado pelo sistema'
    )

    processed_at = models.DateTimeField(
        'Processado em',
        null=True,
        blank=True
    )

    error_message = models.TextField(
        'Mensagem de Erro',
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(
        'Criado em',
        auto_now_add=True
    )

    class Meta:
        verbose_name = 'Evento de Webhook'
        verbose_name_plural = 'Eventos de Webhook'
        ordering = ['-created_at']

        # 🔐 Proteção contra duplicação de eventos
        constraints = [
            models.UniqueConstraint(
                fields=['source', 'external_event_id'],
                name='unique_webhook_event_source_external_id'
            )
        ]

        # Índices para performance do processor
        indexes = [
            models.Index(fields=['processed']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f'{self.source} - {self.event_type} ({self.created_at})'


class AuditLog(models.Model):
    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
        verbose_name='Empresa',
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
        verbose_name='Usuário',
    )

    action = models.CharField(
        'Ação',
        max_length=100
    )

    entity_type = models.CharField(
        'Tipo da Entidade',
        max_length=100
    )

    entity_id = models.CharField(
        'ID da Entidade',
        max_length=255
    )

    metadata_json = models.JSONField(
        'Metadados',
        default=dict,
        blank=True
    )

    created_at = models.DateTimeField(
        'Criado em',
        auto_now_add=True
    )

    class Meta:
        verbose_name = 'Log de Auditoria'
        verbose_name_plural = 'Logs de Auditoria'
        ordering = ['-created_at']

        indexes = [
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f'{self.action} - {self.entity_type} ({self.created_at})'