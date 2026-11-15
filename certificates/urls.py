from django.urls import path

from . import views

app_name = "certificates"

urlpatterns = [
    path("", views.certificates, name="list"),
    path("create/", views.certificate_create, name="create"),
    path("expiring/", views.expiring_certificates, name="expiring"),
    path("statistics/", views.statistics, name="statistics"),
    path("<int:certificate_id>/", views.certificate_detail, name="detail"),
    path("<int:certificate_id>/edit/", views.certificate_edit, name="edit"),
    path("<int:certificate_id>/revoke/", views.certificate_revoke, name="revoke"),
]
