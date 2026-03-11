from django.db import models


class Company(models.Model):
    name = models.CharField('Nome', max_length=255)
    slug = models.SlugField('Slug', max_length=255, unique=True)
    cnpj = models.CharField('CNPJ', max_length=18, blank=True, null=True)
    is_active = models.BooleanField('Ativo', default=True)
    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    updated_at = models.DateTimeField('Atualizado em', auto_now=True)

    class Meta:
        verbose_name = 'Empresa'
        verbose_name_plural = 'Empresas'
        ordering = ['name']

    def __str__(self):
        return self.name