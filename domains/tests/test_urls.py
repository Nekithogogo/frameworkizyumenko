"""Маршруты приложения domains."""
import pytest
from django.urls import resolve, reverse

from domains import views


@pytest.mark.parametrize(
    "name, kwargs, path",
    [
        ("domains:list", {}, "/domains/"),
        ("domains:unprotected", {}, "/domains/unprotected/"),
        ("domains:legacy_detail", {"domain_id": 3}, "/domains/3/"),
        ("domains:detail", {"slug": "example-ru"}, "/domains/example-ru/"),
    ],
)
def test_reverse(name, kwargs, path):
    assert reverse(name, kwargs=kwargs) == path


def test_routes_use_class_based_views():
    assert resolve("/domains/").func.view_class is views.DomainListView
    assert resolve("/domains/example-ru/").func.view_class is views.DomainDetailView
    assert resolve("/domains/3/").func.view_class is views.LegacyDomainRedirectView
    assert resolve("/domains/unprotected/").func is views.unprotected_domains
