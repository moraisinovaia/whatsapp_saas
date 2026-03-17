from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework import routers

from automations.viewsets import MessageTemplateViewSet
from whatsapp.viewsets import ContactViewSet
from billing.viewsets import AsaasCustomerViewSet, ChargeViewSet
from audit.viewsets import WebhookEventViewSet

main_router = routers.DefaultRouter()
main_router.register('templates', MessageTemplateViewSet, basename='templates')
main_router.register('contacts', ContactViewSet, basename='contacts')
main_router.register('asaas-customers', AsaasCustomerViewSet, basename='asaas-customers')
main_router.register('charges', ChargeViewSet, basename='charges')
main_router.register('webhook-events', WebhookEventViewSet, basename='webhook-events')

urlpatterns = [
    path("admin/docs/", include("django.contrib.admindocs.urls")),
    path("admin/", admin.site.urls),
    path("", include("django.contrib.auth.urls")),
    path("", include("home.urls")),
    path("", include("django_app_novadata.urls")),
    path("avatar/", include("avatar.urls")),
    path("advanced_filters/", include("advanced_filters.urls")),

    # APIs do projeto
    path("api/webhooks/whatsapp/", include("whatsapp.urls")),
    path("api/webhooks/asaas/", include("billing.urls")),

    # Painel do cliente
    path("painel/", include("dashboard.urls")),

    path("api/", include(main_router.urls)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs-swagger/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger",
    ),
    path(
        "api/docs-redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),

    path("__reload__/", include("django_browser_reload.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler403 = "home.views.error_403"
handler404 = "home.views.error_404"
handler500 = "home.views.error_500"