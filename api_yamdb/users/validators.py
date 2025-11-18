import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


def validate_username(value):
    """
    Валидатор для проверки имени пользователя.
    Проверяет, что имя не равно 'me' и содержит только допустимые символы.
    """
    if value.lower() == 'me':
        raise ValidationError(
            _(f'{value} служебное имя!')
        )
    if not re.match(r'[\w.@+-]+\Z', value):
        raise ValidationError(_(f'{value} содержит запрещённые символы!'))
