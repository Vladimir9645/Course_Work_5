import os
import requests
from celery import shared_task


@shared_task
def send_telegram_reminder(chat_id, message_text):
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        return "No token"

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = {"chat_id": chat_id, "text": message_text}

    try:
        response = requests.post(url, json=data)
        return response.json()
    except Exception as e:
        return str(e)


@shared_task
def check_habits_for_reminders():
    # Сюда позже вставить логику проверки времени
    return "Habits checked"
