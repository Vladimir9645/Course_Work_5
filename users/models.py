from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Пользователь с полем Telegram chat_id для напоминаний."""
    email = models.EmailField(unique=True, verbose_name="Email")
    telegram_chat_id = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name="Telegram chat_id",
    )

    def __str__(self):
        return self.username

