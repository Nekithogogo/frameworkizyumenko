"""Маршруты приложения users."""
import pytest
from django.contrib.auth import views as auth_views
from django.urls import resolve, reverse

from users import views


@pytest.mark.parametrize(
    "name, path, view_class",
    [
        ("users:login", "/users/login/", auth_views.LoginView),
        ("users:logout", "/users/logout/", auth_views.LogoutView),
        ("users:register", "/users/register/", views.RegisterView),
        ("users:register_done", "/users/register-done/", views.RegisterDoneView),
        ("users:profile", "/users/profile/", views.ProfileUpdateView),
        ("users:password_change", "/users/password-change/", auth_views.PasswordChangeView),
        ("users:password_change_done", "/users/password-change/done/",
         auth_views.PasswordChangeDoneView),
        ("users:password_reset", "/users/password-reset/", auth_views.PasswordResetView),
        ("users:password_reset_done", "/users/password-reset/done/",
         auth_views.PasswordResetDoneView),
        ("users:password_reset_complete", "/users/password-reset/complete/",
         auth_views.PasswordResetCompleteView),
    ],
)
def test_user_routes(name, path, view_class):
    assert reverse(name) == path
    assert resolve(path).func.view_class is view_class


def test_password_reset_confirm_route():
    path = reverse("users:password_reset_confirm", kwargs={"uidb64": "MQ", "token": "abc-123"})
    assert path == "/users/password-reset/MQ/abc-123/"
    assert resolve(path).func.view_class is auth_views.PasswordResetConfirmView
