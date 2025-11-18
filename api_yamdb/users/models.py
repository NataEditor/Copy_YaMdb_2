from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models
from .validators import validate_username

class User(AbstractUser):
    ROLES = (
        ('user', 'Пользователь'),
        ('moderator', 'Модератор'),
        ('admin', 'Администратор'),
    )
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=ROLES, default='user')
    bio = models.TextField(blank=True)
    confirmation_code = models.CharField(max_length=64, blank=True, null=True)

    username_validator = RegexValidator(
        regex=r'^[\w.@+-]+$',
        message='Только буквы, цифры и символы @/./+/-/_ разрешены.'
    )
    username = models.CharField(
        validators=[username_validator, validate_username],
        max_length=150, unique=True
    )

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    @property
    def is_moderator(self):
        return self.role == 'moderator'

    @property
    def is_admin(self):
        return self.is_staff or self.role == 'admin'
