"""Имена маршрутов приложения certificates и связанные с ними представления."""
import pytest
from django.urls import resolve, reverse

from certificates import views


@pytest.mark.parametrize(
    "name, kwargs, path, view",
    [
        ("certificates:list", {}, "/certificates/", views.CertificateListView),
        ("certificates:create", {}, "/certificates/create/", views.CertificateCreateView),
        ("certificates:detail", {"certificate_id": 7}, "/certificates/7/",
         views.CertificateDetailView),
        ("certificates:edit", {"certificate_id": 7}, "/certificates/7/edit/",
         views.CertificateUpdateView),
    ],
)
def test_class_based_routes(name, kwargs, path, view):
    assert reverse(name, kwargs=kwargs) == path
    assert resolve(path).func.view_class is view


@pytest.mark.parametrize(
    "name, kwargs, path, view",
    [
        ("certificates:revoke", {"certificate_id": 7}, "/certificates/7/revoke/",
         views.certificate_revoke),
        ("certificates:expiring", {}, "/certificates/expiring/", views.expiring_certificates),
        ("certificates:statistics", {}, "/certificates/statistics/", views.statistics),
    ],
)
def test_function_routes(name, kwargs, path, view):
    assert reverse(name, kwargs=kwargs) == path
    assert resolve(path).func is view
