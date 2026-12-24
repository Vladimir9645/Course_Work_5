from rest_framework import serializers

from .models import Habit


class HabitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Habit
        fields = [
            "id",
            "user",
            "action",
            "location",
            "time",
            "is_pleasant",
            "linked_habit",
            "reward",
            "periodicity",
            "duration_seconds",
            "is_public",
        ]
        read_only_fields = ["user"]

    def validate(self, data):
        """Валидация на уровне сериализатора (для красивых ошибок в API)."""
        is_pleasant = data.get("is_pleasant", getattr(self.instance, "is_pleasant", False))
        reward = data.get("reward", getattr(self.instance, "reward", None))
        linked = data.get("linked_habit", getattr(self.instance, "linked_habit", None))
        duration = data.get("duration_seconds", getattr(self.instance, "duration_seconds", None))
        periodicity = data.get("periodicity", getattr(self.instance, "periodicity", None))

        if reward and linked:
            raise serializers.ValidationError("Нельзя одновременно указать и связанную привычку, и вознаграждение.")
        if is_pleasant and (reward or linked):
            raise serializers.ValidationError("У приятной привычки не может быть вознаграждения или связанной привычки.")
        if linked is not None and linked is not False and linked and not linked.is_pleasant:
            raise serializers.ValidationError("Связанная привычка должна быть приятной.")
        if duration is not None and duration > 120:
            raise serializers.ValidationError("Время выполнения не может превышать 120 секунд.")
        if periodicity is not None and not (1 <= periodicity <= 7):
            raise serializers.ValidationError("Периодичность должна быть от 1 до 7 дней.")
        return data

