"""Общие фикстуры автоматизированных тестов CertHub (pytest-django).

Все объекты создаются в отдельной тестовой базе данных, которую pytest-django
создаёт перед запуском и удаляет после него. Рабочая база db.sqlite3 не
используется и не изменяется.
"""
from datetime import date, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import Client

from certificates.models import Certificate
from domains.models import Domain, Organization

User = get_user_model()
PASSWORD = "Test-Password-731"
MANAGER_PERMISSIONS = ("view_certificate", "change_certificate", "revoke_any_certificate")


@pytest.fixture(autouse=True)
def fast_password_hasher(settings):
    """Быстрый хешер паролей только для тестов: PBKDF2 заметно замедляет набор."""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture
def password():
    """Пароль, с которым создаются тестовые пользователи."""
    return PASSWORD


@pytest.fixture
def user(db):
    """Обычный пользователь (пользователь А)."""
    return User.objects.create_user(
        username="test_user",
        email="test_user@example.com",
        password=PASSWORD,
        name="Тестовый пользователь",
    )


@pytest.fixture
def another_user(db):
    """Второй пользователь (пользователь Б) для проверки разграничения доступа."""
    return User.objects.create_user(
        username="another_user",
        email="another_user@example.com",
        password=PASSWORD,
        name="Другой пользователь",
    )


@pytest.fixture
def manager(db):
    """Участник группы «Менеджеры сертификатов» с правами на любые сертификаты."""
    group = Group.objects.create(name="Менеджеры сертификатов")
    group.permissions.set(Permission.objects.filter(codename__in=MANAGER_PERMISSIONS))
    manager = User.objects.create_user(
        username="manager", email="manager@example.com", password=PASSWORD, name="Менеджер"
    )
    manager.groups.add(group)
    return manager


@pytest.fixture
def organization(db):
    return Organization.objects.create(
        name="ООО «Тест»", inn="5000000001", email="security@test.example"
    )


@pytest.fixture
def domain(organization):
    """Домен без сертификатов из исходных данных."""
    return Domain.objects.create(name="secure.test.example", organization=organization)


@pytest.fixture
def another_domain(organization):
    return Domain.objects.create(name="other.test.example", organization=organization)


def make_certificate(serial, domain, owner=None, start=0, days=90, **extra):
    """Создаёт сертификат со сроком [сегодня + start; сегодня + start + days]."""
    valid_from = date.today() + timedelta(days=start)
    return Certificate.objects.create(
        serial_number=serial,
        domain=domain,
        organization=domain.organization,
        owner=owner,
        valid_from=valid_from,
        valid_to=valid_from + timedelta(days=days),
        **extra,
    )


@pytest.fixture
def certificate_factory(db):
    """Фабрика сертификатов для тестов, которым нужны особые сроки."""
    return make_certificate


@pytest.fixture
def certificate(domain, user):
    """Действующий сертификат пользователя А."""
    return make_certificate("TEST-0001", domain, owner=user)


@pytest.fixture
def revoked_certificate(another_domain, user):
    """Отозванный сертификат пользователя А."""
    return make_certificate("TEST-0002", another_domain, owner=user, is_revoked=True)


@pytest.fixture
def expired_certificate(another_domain, user):
    """Истёкший сертификат пользователя А."""
    return make_certificate("TEST-0003", another_domain, owner=user, start=-400, days=365)


@pytest.fixture
def another_certificate(another_domain, another_user):
    """Действующий сертификат пользователя Б."""
    return make_certificate("TEST-0004", another_domain, owner=another_user, start=1)


@pytest.fixture
def certificate_data(domain):
    """Корректные данные формы выпуска сертификата для свободного домена."""
    return {
        "serial_number": "TEST-NEW-01",
        "cert_type": Certificate.Type.OV,
        "domain": domain.pk,
        "valid_from": date.today().isoformat(),
        "valid_to": (date.today() + timedelta(days=90)).isoformat(),
    }


@pytest.fixture
def authenticated_client(client, user):
    """Тестовый клиент, авторизованный как пользователь А."""
    client.force_login(user)
    return client


@pytest.fixture
def another_client(another_user):
    """Отдельный клиент, авторизованный как пользователь Б."""
    other = Client()
    other.force_login(another_user)
    return other


@pytest.fixture
def manager_client(manager):
    other = Client()
    other.force_login(manager)
    return other
