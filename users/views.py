from rest_framework import generics, permissions
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import User
from .serializers import UserRegisterSerializer, UserSerializer, MyTokenObtainPairSerializer


class UserRegisterView(generics.CreateAPIView):
    """Регистрация нового пользователя. Доступна без токена."""
    queryset = User.objects.all()
    serializer_class = UserRegisterSerializer
    permission_classes = [permissions.AllowAny]


class MyTokenObtainPairView(TokenObtainPairView):
    """Авторизация: выдаёт access и refresh токены."""
    serializer_class = MyTokenObtainPairSerializer


class UserProfileView(generics.RetrieveUpdateAPIView):
    """Профиль текущего пользователя (просмотр и редактирование своего профиля)."""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user
