from django.urls import path
from . import views

app_name = 'billing'

urlpatterns = [
    path('webhook/', views.asaas_webhook, name='asaas_webhook'),
]