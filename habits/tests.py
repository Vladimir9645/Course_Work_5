import os
from datetime import datetime, timedelta

import requests
from celery import shared_task
from django.conf import settings

from .models import Habit


@shared_task
def send_telegram_reminder(chat_id: str, message_text: str):
    """Отправка сообщения пользователю в Telegram."""
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", None)
    if not token or not chat_id:
        return "No token or chat_id"

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        response = requests.post(url, json={"chat_id": chat_id, "text": message_text}, timeout=10)
        return response.json()
    except requests.RequestException as e:
        return str(e)


@shared_task
def check_habits_for_reminders():
    """
    Задача для Celery Beat: находит привычки, время которых наступило,
    и отправляет напоминания в Telegram.
    Запускается каждую минуту.
    """
    now = datetime.now()
    habits = Habit.objects.filter(
        linked_habit__isnull=False,
    ) | Habit.objects.filter(reward__isnull=False)

    for habit in habits.select_related("user"):
        chat_id = habit.user.telegram_chat_id
        if not chat_id:
            continue

        # Проверяем, совпадает ли текущее время со временем привычки (с точностью до минуты)
        if habit.time.hour == now.hour and habit.time.minute == now.minute:
            message = f"Напоминание: пора выполнить привычку «{habit.action}» в {habit.location}."
            send_telegram_reminder.delay(chat_id, message)

    return "Habits checked"

