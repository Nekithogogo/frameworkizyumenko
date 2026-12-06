from django.urls import path

from . import views

app_name = "certificates"

urlpatterns = [
    path("", views.CertificateListView.as_view(), name="list"),
    path("create/", views.CertificateCreateView.as_view(), name="create"),
    path("expiring/", views.expiring_certificates, name="expiring"),
    path("statistics/", views.statistics, name="statistics"),
    path(
        "<int:certificate_id>/",
        views.CertificateDetailView.as_view(),
        name="detail",
    ),
    path(
        "<int:certificate_id>/edit/",
        views.CertificateUpdateView.as_view(),
        name="edit",
    ),
    path("<int:certificate_id>/revoke/", views.certificate_revoke, name="revoke"),
]
