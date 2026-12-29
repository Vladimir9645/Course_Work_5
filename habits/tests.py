from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Habit

User = get_user_model()


class HabitModelTest(APITestCase):
    """Тесты модели Habit и её валидаторов."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser", email="test@example.com", password="TestPass123"
        )

    def _base_habit_data(self):
        return {
            "action": "Бегать",
            "location": "Парк",
            "time": "08:00",
            "duration_seconds": 60,
            "periodicity": 1,
        }

    def test_create_valid_habit(self):
        habit = Habit.objects.create(user=self.user, **self._base_habit_data())
        self.assertEqual(habit.action, "Бегать")
        self.assertFalse(habit.is_pleasant)
        self.assertFalse(habit.is_public)

    def test_duration_max_120_seconds(self):
        data = self._base_habit_data() | {"duration_seconds": 121}
        habit = Habit(user=self.user, **data)
        with self.assertRaises(ValidationError):
            habit.full_clean()

    def test_periodicity_max_7_days(self):
        data = self._base_habit_data() | {"periodicity": 8}
        habit = Habit(user=self.user, **data)
        with self.assertRaises(ValidationError):
            habit.full_clean()

    def test_pleasant_habit_cannot_have_reward(self):
        data = self._base_habit_data() | {
            "is_pleasant": True,
            "reward": "Съесть пирожное",
        }
        habit = Habit(user=self.user, **data)
        with self.assertRaises(ValidationError):
            habit.full_clean()

    def test_pleasant_habit_cannot_have_linked_habit(self):
        pleasant = Habit.objects.create(
            user=self.user, action="Смотреть сериал", location="Дом",
            time="21:00", duration_seconds=60, periodicity=1, is_pleasant=True,
        )
        data = self._base_habit_data() | {
            "is_pleasant": True,
            "linked_habit": pleasant,
        }
        habit = Habit(user=self.user, **data)
        with self.assertRaises(ValidationError):
            habit.full_clean()

    def test_reward_and_linked_habit_mutually_exclusive(self):
        pleasant = Habit.objects.create(
            user=self.user, action="Пить чай", location="Кухня",
            time="20:00", duration_seconds=60, periodicity=1, is_pleasant=True,
        )
        data = self._base_habit_data() | {
            "linked_habit": pleasant,
            "reward": "Съесть пирожное",
        }
        habit = Habit(user=self.user, **data)
        with self.assertRaises(ValidationError):
            habit.full_clean()

    def test_linked_habit_must_be_pleasant(self):
        useful = Habit.objects.create(
            user=self.user, action="Утренняя зарядка", location="Дом",
            time="07:00", duration_seconds=60, periodicity=1,
        )
        data = self._base_habit_data() | {"linked_habit": useful}
        habit = Habit(user=self.user, **data)
        with self.assertRaises(ValidationError):
            habit.full_clean()


class HabitAPITest(APITestCase):
    """Тесты API: авторизация, права доступа, пагинация."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="owner", email="owner@example.com", password="TestPass123"
        )
        self.other_user = User.objects.create_user(
            username="other", email="other@example.com", password="TestPass123"
        )

    def _auth(self, user):
        response = self.client.post(
            reverse("token_obtain_pair"),
            {"username": user.username, "password": "TestPass123"},
        )
        self.client.credentials(
            **{"HTTP_AUTHORIZATION": f"Bearer {response.json()['access']}"}
        )

    def _create_habit(self, user, is_public=False):
        return Habit.objects.create(
            user=user, action=f"Действие {user.username}", location="Парк",
            time="08:00", duration_seconds=60, periodicity=1, is_public=is_public,
        )

    def test_registration(self):
        response = self.client.post(
            reverse("register"),
            {"username": "newuser", "email": "new@example.com", "password": "NewPass1234"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username="newuser").exists())

    def test_token_obtain(self):
        response = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "owner", "password": "TestPass123"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.json())

    def test_authenticated_user_sees_own_habits(self):
        habit = self._create_habit(self.user)
        self._auth(self.user)
        response = self.client.get(reverse("habit-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["results"][0]["id"], habit.id)

    def test_user_cannot_edit_other_users_habit(self):
        habit = self._create_habit(self.user)
        self._auth(self.other_user)
        response = self.client.patch(
            reverse("habit-detail", args=[habit.id]), {"action": "Взлом"}
        )
        # Чужая приватная привычка скрыта фильтром queryset — 404, а не 403
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_user_cannot_delete_other_users_habit(self):
        habit = self._create_habit(self.user)
        self._auth(self.other_user)
        response = self.client.delete(reverse("habit-detail", args=[habit.id]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_public_habits_visible_without_auth(self):
        self._create_habit(self.user, is_public=True)
        self._create_habit(self.user, is_public=False)
        response = self.client.get(reverse("habit-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.json()["results"]
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]["is_public"])

    def test_pagination_five_per_page(self):
        for i in range(7):
            Habit.objects.create(
                user=self.user, action=f"Привычка {i}", location="Парк",
                time="08:00", duration_seconds=60, periodicity=1,
            )
        self._auth(self.user)
        response = self.client.get(reverse("habit-list"))
        data = response.json()
        self.assertEqual(data["count"], 7)
        self.assertEqual(len(data["results"]), 5)  # Требование курсовой: 5 на страницу
        self.assertIn("limit", data)
        self.assertIn("offset", data)
