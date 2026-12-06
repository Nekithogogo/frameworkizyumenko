from django.urls import path

from . import views

app_name = "domains"

urlpatterns = [
    path("", views.DomainListView.as_view(), name="list"),
    path("unprotected/", views.unprotected_domains, name="unprotected"),
    path(
        "<int:domain_id>/",
        views.LegacyDomainRedirectView.as_view(),
        name="legacy_detail",
    ),
    path("<slug:slug>/", views.DomainDetailView.as_view(), name="detail"),
]
