"""Регистрация и профиль пользователя."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView, UpdateView

from certhub.utils import DataMixin

from .forms import CustomUserCreationForm, UserProfileForm
from .models import User


class RegisterView(DataMixin, CreateView):
    """Регистрация: UserCreationForm проверяет пароль и сохраняет его хеш."""

    form_class = CustomUserCreationForm
    template_name = "registration/register.html"
    success_url = reverse_lazy("users:register_done")
    title_page = "Регистрация"


class RegisterDoneView(DataMixin, TemplateView):
    """Страница подтверждения успешной регистрации."""

    template_name = "registration/register_done.html"
    title_page = "Регистрация завершена"


class ProfileUpdateView(LoginRequiredMixin, DataMixin, SuccessMessageMixin, UpdateView):
    """Профиль текущего пользователя: имя для отображения и e-mail."""

    model = User
    form_class = UserProfileForm
    template_name = "registration/profile.html"
    success_url = reverse_lazy("users:profile")
    success_message = "Изменения профиля сохранены."
    title_page = "Мой профиль"

    def get_object(self, queryset=None):
        # Профиль всегда принадлежит request.user: идентификатор
        # пользователя в адресе не передаётся, чужие данные недоступны.
        return self.request.user
