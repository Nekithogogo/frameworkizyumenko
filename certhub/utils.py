"""Общие примеси классовых представлений CertHub."""


class DataMixin:
    """Унифицирует заголовок страницы, пагинацию и дополнительный контекст."""

    # Заголовок страницы по умолчанию.
    title_page = None
    # Количество записей на странице для классов-списков.
    paginate_by = 5
    # Дополнительные статические данные для шаблона.
    extra_context = {}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Копируем словарь, чтобы не изменять общий атрибут класса.
        self.extra_context = dict(self.extra_context or {})
        if self.title_page:
            self.extra_context["title"] = self.title_page

    def get_mixin_context(self, context, **kwargs):
        # Добавляем заголовок, если он задан в классе представления.
        if self.title_page:
            context["title"] = self.title_page
        # Дополняем контекст переданными значениями.
        context.update(kwargs)
        return context
