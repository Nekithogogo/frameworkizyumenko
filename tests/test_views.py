"""Проверка маршрутов и страниц Django-приложения."""
import os

import django
import pytest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "certhub.settings")
django.setup()

from django.test import Client, override_settings  # noqa: E402


@pytest.fixture
def client() -> Client:
    return Client(HTTP_HOST="localhost")


@pytest.mark.parametrize("url", [
    "/",
    "/domains/",
    "/domains/example-ru/",
    "/domains/unprotected/",
    "/domains/unprotected/?date=2026-10-25",
    "/certificates/expiring/",
    "/certificates/expiring/?days=abc",
    "/certificates/statistics/",
    "/certificates/statistics/?min_domains=3",
])
def test_pages_open(client, url):
    assert client.get(url).status_code == 200


def test_legacy_domain_url_redirects_to_slug(client):
    response = client.get("/domains/1/")
    assert response.status_code == 301
    assert response["Location"] == "/domains/example-ru/"


@pytest.mark.parametrize("url", [
    "/domains/999/",
    "/domains/no-such-domain/",
])
def test_missing_objects_return_404(client, url):
    with override_settings(DEBUG=False):
        response = client.get(url)
    assert response.status_code == 404
    assert "страница не найдена" in response.content.decode()


def test_domain_page_shows_owner_and_certificates(client):
    content = client.get("/domains/3/", follow=True).content.decode()
    assert "api.techno.com" in content
    assert "АО «Техно»" in content
    assert "CH-000003" in content
    assert "CH-000004" in content


@pytest.mark.parametrize("url", [
    "/certificates/",
    "/certificates/1/",
    "/certificates/create/",
    "/certificates/1/edit/",
    "/users/profile/",
])
def test_private_pages_redirect_anonymous_to_login(client, url):
    response = client.get(url)
    assert response.status_code == 302
    assert response["Location"] == f"/users/login/?next={url}"


def test_custom_404_page(client):
    with override_settings(DEBUG=False):
        response = client.get("/nonexistent/")
    assert response.status_code == 404
    assert "страница не найдена" in response.content.decode()


def test_pages_use_base_template_and_static(client):
    content = client.get("/domains/").content.decode()
    assert "/static/homepage/css/style.css" in content
    assert "/static/homepage/img/logo.png" in content
    assert "/static/homepage/js/main.js" in content
    assert 'href="/domains/"' in content


def test_home_page_shows_status_summary(client):
    content = client.get("/").content.decode()
    assert "Сертификаты по статусам" in content
    assert "Требуют продления" in content


def test_unprotected_domains_page_uses_date_parameter(client):
    content = client.get("/domains/unprotected/?date=2026-10-25").content
    content = content.decode()
    assert "mail.techno.com" in content
    assert "ivanov-blog.ru" in content
    assert "shop.example.ru" not in content


def test_unprotected_domains_page_rejects_bad_date(client):
    content = client.get("/domains/unprotected/?date=31.12").content.decode()
    assert "Укажите дату" in content


def test_statistics_page_shows_aggregates(client):
    content = client.get("/certificates/statistics/").content.decode()
    assert "По типам сертификатов" in content
    assert "АО «Техно»" in content
    assert "7812345678" in content


def test_pages_show_data_from_orm(client):
    from domains.models import Domain

    domain = Domain.objects.get(pk=1)
    old_name = domain.name
    try:
        domain.name = "renamed.example.ru"
        domain.save(update_fields=("name",))
        content = client.get("/domains/").content.decode()
        assert "renamed.example.ru" in content
    finally:
        domain.name = old_name
        domain.save(update_fields=("name",))
