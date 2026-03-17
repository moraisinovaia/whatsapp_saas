from django.urls import path

from . import views
from .api_views import agent_config_api, conversation_test_api

app_name = 'dashboard'

urlpatterns = [
    path('', views.dashboard_home, name='home'),
    path('api/agent/', agent_config_api, name='agent_config_api'),
    path('api/conversation-test/', conversation_test_api, name='conversation_test_api'),
    path('agente/', views.agent_config_view, name='agent_config'),
    path('templates/', views.template_list, name='template_list'),
    path('templates/novo/', views.template_create, name='template_create'),
    path('templates/<int:pk>/editar/', views.template_edit, name='template_edit'),
    path('contatos/', views.contact_list, name='contact_list'),
    path('cobrancas/', views.charge_list, name='charge_list'),
    path('integracoes/', views.integrations_view, name='integrations'),
]