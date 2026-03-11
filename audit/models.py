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
    external_event_id = models.CharField('ID Externo', max_length=255, blank=True, null=True)
    payload_json = models.JSONField('Payload', default=dict)
    processed = models.BooleanField('Processado', default=False)
    processed_at = models.DateTimeField('Processado em', null=True, blank=True)
    error_message = models.TextField('Mensagem de Erro', blank=True, null=True)
    created_at = models.DateTimeField('Criado em', auto_now_add=True)

    class Meta:
        verbose_name = 'Evento de Webhook'
        verbose_name_plural = 'Eventos de Webhook'
        ordering = ['-created_at']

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
    action = models.CharField('Ação', max_length=100)
    entity_type = models.CharField('Tipo da Entidade', max_length=100)
    entity_id = models.CharField('ID da Entidade', max_length=255)
    metadata_json = models.JSONField('Metadados', default=dict, blank=True)
    created_at = models.DateTimeField('Criado em', auto_now_add=True)

    class Meta:
        verbose_name = 'Log de Auditoria'
        verbose_name_plural = 'Logs de Auditoria'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.action} - {self.entity_type} ({self.created_at})'