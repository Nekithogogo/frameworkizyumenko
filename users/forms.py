"""Формы входа, регистрации и профиля пользователя."""
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm, UsernameField

from .models import User


class LoginForm(AuthenticationForm):
    """Форма входа: проверку учётных данных выполняет AuthenticationForm."""

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Неверное имя пользователя или пароль.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Имя пользователя"
        self.fields["password"].label = "Пароль"


class EmailUniqueMixin:
    """Проверка уникальности e-mail: он используется для восстановления пароля."""

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        users = User.objects.filter(email__iexact=email)
        if self.instance.pk:
            users = users.exclude(pk=self.instance.pk)
        if users.exists():
            raise forms.ValidationError(
                "Пользователь с таким адресом электронной почты уже зарегистрирован."
            )
        return email


class CustomUserCreationForm(EmailUniqueMixin, UserCreationForm):
    """Регистрация: логин, имя для отображения, e-mail и пароль дважды."""

    username = UsernameField(label="Логин", max_length=150)
    name = forms.CharField(label="Имя для отображения", max_length=150)
    email = forms.EmailField(label="Электронная почта", required=True)

    class Meta:
        model = User
        fields = ("username", "name", "email")

    field_order = ["username", "name", "email", "password1", "password2"]


class UserProfileForm(EmailUniqueMixin, forms.ModelForm):
    """Профиль: логин в форму не входит и поэтому не может быть изменён."""

    class Meta:
        model = User
        fields = ("name", "email")
        labels = {
            "name": "Имя для отображения",
            "email": "Электронная почта",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True
