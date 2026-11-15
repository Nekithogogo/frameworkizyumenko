from django.urls import path

from . import views

app_name = "domains"

urlpatterns = [
    path("", views.domains, name="list"),
    path("unprotected/", views.unprotected_domains, name="unprotected"),
    path("<int:domain_id>/", views.legacy_domain_detail, name="legacy_detail"),
    path("<slug:slug>/", views.domain_detail, name="detail"),
]
