"""Главная страница, общий шаблон и примесь DataMixin."""
from django.urls import reverse
from django.views.generic import TemplateView

from certhub.utils import DataMixin
from certificates.models import Certificate
from domains.models import Domain, Organization


def test_homepage_opens(client, db):
    """Главная страница доступна без авторизации."""
    response = client.get("/")
    assert response.status_code == 200


def test_homepage_template_and_summary(client, certificate):
    response = client.get(reverse("homepage:index"))
    assert "homepage/index.html" in [t.name for t in response.templates]
    assert response.context["summary"] == {
        "organizations_count": Organization.objects.count(),
        "domains_count": Domain.objects.count(),
        "certificates_count": Certificate.objects.count(),
    }
    assert sum(item["certificates_count"] for item in response.context["status_counts"]) <= \
        Certificate.objects.count()


def test_homepage_title_comes_from_mixin(client, db):
    response = client.get(reverse("homepage:index"))
    assert response.context["title"] == "Главная"
    assert "<title>Главная – CertHub</title>" in response.content.decode()


def test_base_template_static_and_navigation(client, db):
    content = client.get(reverse("homepage:index")).content.decode()
    assert "/static/homepage/css/style.css" in content
    assert "/static/homepage/js/main.js" in content
    assert reverse("users:login") in content
    assert reverse("users:register") in content


def test_navigation_for_authenticated_user(authenticated_client):
    content = authenticated_client.get(reverse("homepage:index")).content.decode()
    assert "Тестовый пользователь" in content
    assert reverse("users:profile") in content
    assert f'action="{reverse("users:logout")}"' in content
    assert 'href="/users/login/"' not in content


def test_custom_404_page(client, db):
    """В тестах DEBUG=False, поэтому срабатывает собственный handler404."""
    response = client.get("/no-such-page/")
    assert response.status_code == 404
    assert "homepage/404.html" in [t.name for t in response.templates]


class TitledView(DataMixin, TemplateView):
    template_name = "homepage/index.html"
    title_page = "Первая страница"


class UntitledView(DataMixin, TemplateView):
    template_name = "homepage/index.html"


def test_mixin_title_does_not_leak_between_views(rf):
    """Заголовок одного представления не попадает в общий extra_context класса."""
    TitledView.as_view()(rf.get("/"))
    view = UntitledView()
    assert "title" not in view.extra_context
    assert DataMixin.extra_context == {}


def test_mixin_dynamic_title_and_pagination():
    view = TitledView()
    assert view.paginate_by == 5
    context = view.get_mixin_context({}, title="Другой", extra=1)
    assert context == {"title": "Другой", "extra": 1}
