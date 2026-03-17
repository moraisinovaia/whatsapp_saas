from django.urls import path
from . import views

app_name = 'whatsapp'

urlpatterns = [
    path('webhook/', views.whatsapp_webhook, name='webhook'),
    path('send-message/', views.send_message, name='send_message'),
    path('messages/<int:message_id>/context/', views.message_context, name='message_context'),
    path(
        'conversations/<int:conversation_id>/recent-messages/',
        views.recent_conversation_messages,
        name='recent_conversation_messages',
    ),
]