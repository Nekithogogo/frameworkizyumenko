"""Регистрация, вход/выход, профиль, смена и восстановление пароля."""
import re

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.urls import reverse


User = get_user_model()


def test_register_creates_user_and_shows_done_page(client, db):
    response = client.post(reverse("users:register"), {
        "username": "new_user", "name": "Новый", "email": "new@example.com",
        "password1": "Strong-Pass-8462", "password2": "Strong-Pass-8462",
    }, follow=True)
    assert response.redirect_chain == [(reverse("users:register_done"), 302)]
    assert "Регистрация завершена" in response.content.decode()
    assert User.objects.get(username="new_user").check_password("Strong-Pass-8462")


def test_register_with_errors_does_not_create_user(client, user):
    response = client.post(reverse("users:register"), {
        "username": "test_user", "name": "Дубль", "email": "x@example.com",
        "password1": "Strong-Pass-8462", "password2": "Strong-Pass-8462",
    })
    assert response.status_code == 200
    assert "username" in response.context["form"].errors
    assert User.objects.filter(username="test_user").count() == 1


def test_login_success_redirects_home(client, user, password):
    response = client.post(reverse("users:login"),
                           {"username": "test_user", "password": password})
    assert response.status_code == 302
    assert response["Location"] == reverse("homepage:index")
    assert int(client.session["_auth_user_id"]) == user.pk


def test_login_respects_next(client, user, password):
    url = reverse("users:login") + "?next=/certificates/"
    response = client.post(url, {"username": "test_user", "password": password,
                                 "next": "/certificates/"})
    assert response["Location"] == "/certificates/"


def test_login_failure_shows_error(client, user):
    response = client.post(reverse("users:login"),
                           {"username": "test_user", "password": "wrong"})
    assert response.status_code == 200
    assert "Неверное имя пользователя или пароль." in response.content.decode()
    assert "_auth_user_id" not in client.session


def test_logout_requires_post_and_ends_session(authenticated_client):
    assert authenticated_client.get(reverse("users:logout")).status_code == 405
    response = authenticated_client.post(reverse("users:logout"))
    assert response["Location"] == reverse("homepage:index")
    assert "_auth_user_id" not in authenticated_client.session


@pytest.mark.parametrize("url_name", ["users:profile", "users:password_change"])
def test_private_user_pages_redirect_anonymous(client, db, url_name):
    url = reverse(url_name)
    response = client.get(url)
    assert response.status_code == 302
    assert response["Location"] == f"{reverse('users:login')}?next={url}"


def test_profile_shows_current_user(authenticated_client, user):
    response = authenticated_client.get(reverse("users:profile"))
    assert response.context["object"] == user
    assert 'value="test_user" readonly' in response.content.decode()


def test_profile_updates_name_and_email_but_not_username(authenticated_client, user):
    response = authenticated_client.post(reverse("users:profile"), {
        "name": "Новое имя", "email": "renamed@example.com", "username": "hacker",
    }, follow=True)
    user.refresh_from_db()
    assert (user.name, user.email, user.username) == (
        "Новое имя", "renamed@example.com", "test_user"
    )
    assert "Изменения профиля сохранены." in response.content.decode()


def test_profile_edits_only_own_record(authenticated_client, user, another_user):
    """Идентификатор в адресе не передаётся: изменить чужой профиль нельзя."""
    authenticated_client.post(reverse("users:profile"),
                              {"name": "Изменено", "email": "changed@example.com"})
    another_user.refresh_from_db()
    assert another_user.name == "Другой пользователь"


def test_password_change(authenticated_client, user, password):
    response = authenticated_client.post(reverse("users:password_change"), {
        "old_password": password,
        "new_password1": "New-Strong-Pass-5127",
        "new_password2": "New-Strong-Pass-5127",
    })
    assert response["Location"] == reverse("users:password_change_done")
    user.refresh_from_db()
    assert user.check_password("New-Strong-Pass-5127")


def test_password_reset_full_flow(client, user):
    """Письмо со ссылкой формируется, ссылка позволяет задать новый пароль один раз."""
    response = client.post(reverse("users:password_reset"), {"email": user.email})
    assert response["Location"] == reverse("users:password_reset_done")
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == [user.email]
    assert message.subject == "Восстановление пароля CertHub"
    link = re.search(r"http://testserver(/users/password-reset/\S+/)", message.body).group(1)

    set_password_page = client.get(link, follow=True)
    assert set_password_page.context["validlink"] is True
    form_url = set_password_page.redirect_chain[-1][0]
    response = client.post(form_url, {"new_password1": "Reset-Pass-9314",
                                      "new_password2": "Reset-Pass-9314"})
    assert response["Location"] == reverse("users:password_reset_complete")
    user.refresh_from_db()
    assert user.check_password("Reset-Pass-9314")
    # После смены пароля токен становится недействительным.
    assert client.get(link, follow=True).context["validlink"] is False


def test_password_reset_for_unknown_email_sends_nothing(client, db):
    response = client.post(reverse("users:password_reset"), {"email": "nobody@example.com"})
    assert response["Location"] == reverse("users:password_reset_done")
    assert mail.outbox == []
