"""Пользовательская модель users.User."""
from django.conf import settings
from django.contrib.auth import get_user_model


User = get_user_model()


def test_custom_user_model_is_active():
    assert settings.AUTH_USER_MODEL == "users.User"
    assert User._meta.label == "users.User"
    assert User.REQUIRED_FIELDS == ["email", "name"]


def test_create_user_hashes_password(user, password):
    assert user.pk is not None
    assert user.password != password
    assert user.check_password(password)
    assert not user.check_password("wrong")
    assert user.is_staff is False and user.is_superuser is False


def test_str_uses_display_name_or_username(user, password):
    assert str(user) == "Тестовый пользователь"
    nameless = User.objects.create_user(username="nameless", password=password)
    assert str(nameless) == "nameless"


def test_create_superuser(db, password):
    admin = User.objects.create_superuser(
        username="root", email="root@example.com", password=password, name="Root"
    )
    assert admin.is_staff and admin.is_superuser
    assert admin.has_perm("certificates.revoke_any_certificate")


def test_group_permissions_and_custom_permission(manager, user):
    assert manager.groups.filter(name="Менеджеры сертификатов").exists()
    assert manager.has_perm("certificates.change_certificate")
    assert manager.has_perm("certificates.revoke_any_certificate")
    assert not user.has_perm("certificates.change_certificate")
