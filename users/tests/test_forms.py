"""Формы регистрации, входа и профиля."""
import pytest

from users.forms import CustomUserCreationForm, LoginForm, UserProfileForm


@pytest.fixture
def registration_data():
    return {
        "username": "new_user",
        "name": "Новый пользователь",
        "email": "new_user@example.com",
        "password1": "Strong-Pass-8462",
        "password2": "Strong-Pass-8462",
    }


def test_registration_form_valid(db, registration_data):
    form = CustomUserCreationForm(data=registration_data)
    assert form.is_valid(), form.errors
    user = form.save()
    assert user.name == "Новый пользователь"
    assert user.check_password("Strong-Pass-8462")


def test_registration_field_order():
    assert list(CustomUserCreationForm().fields) == [
        "username", "name", "email", "password1", "password2"
    ]


@pytest.mark.parametrize(
    "changes, field",
    [
        ({"username": "test_user"}, "username"),
        ({"password2": "Other-Pass-8462"}, "password2"),
        ({"email": "not-an-email"}, "email"),
        ({"email": "TEST_USER@example.com"}, "email"),
        ({"name": ""}, "name"),
        ({"password1": "12345678", "password2": "12345678"}, "password2"),
    ],
)
def test_registration_form_rejects_invalid_data(user, registration_data, changes, field):
    registration_data.update(changes)
    form = CustomUserCreationForm(data=registration_data)
    assert not form.is_valid()
    assert field in form.errors


def test_login_form_custom_labels_and_error(user, rf):
    form = LoginForm(request=rf.get("/"), data={"username": "test_user", "password": "bad"})
    assert form.fields["username"].label == "Имя пользователя"
    assert not form.is_valid()
    assert form.non_field_errors() == ["Неверное имя пользователя или пароль."]


def test_profile_form_has_no_username_field():
    assert list(UserProfileForm().fields) == ["name", "email"]


def test_profile_form_email_must_be_unique(user, another_user):
    form = UserProfileForm(instance=user, data={"name": "А", "email": another_user.email})
    assert not form.is_valid()
    assert "email" in form.errors
    same = UserProfileForm(instance=user, data={"name": "А", "email": user.email})
    assert same.is_valid(), same.errors
