
import json

from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from rest_framework import status

from .serializers import RegistrationSerializer


@ensure_csrf_cookie
@require_GET
def csrf_token(request):
    """Выдаёт CSRF-токен для безопасных POST-запросов."""

    return JsonResponse({
        "csrfToken": get_token(request)
    })


@csrf_protect
@require_POST
def register(request):
    """Регистрация и автоматический вход пользователя."""

    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"detail": "Некорректный JSON."},
            status=status.HTTP_400_BAD_REQUEST
        )

    serializer = RegistrationSerializer(data=data)

    if not serializer.is_valid():
        return JsonResponse(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    user = serializer.save()
    login(request, user)

    return JsonResponse(
        {
            "id": user.id,
            "email": user.email,
            "display_name": user.display_name,
            "detail": "Регистрация прошла успешно. Вы вошли в систему."
        },
        status=status.HTTP_201_CREATED
    )


@csrf_protect
@require_POST
def login_view(request):
    """Вход зарегистрированного пользователя."""

    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"detail": "Некорректный JSON."},
            status=status.HTTP_400_BAD_REQUEST
        )

    email = data.get("email", "").strip()
    password = data.get("password", "")

    if not email or not password:
        return JsonResponse(
            {"detail": "Введите email и пароль."},
            status=status.HTTP_400_BAD_REQUEST
        )

    user = authenticate(
        request,
        username=email,
        password=password
    )

    if user is None:
        return JsonResponse(
            {"detail": "Неверный email или пароль."},
            status=status.HTTP_400_BAD_REQUEST
        )

    login(request, user)

    return JsonResponse({
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "detail": "Вы успешно вошли в систему."
    })


@csrf_protect
@require_POST
def logout_view(request):
    """Выход из аккаунта."""

    if not request.user.is_authenticated:
        return JsonResponse(
            {"detail": "Вы не авторизованы."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    logout(request)

    return JsonResponse({
        "detail": "Вы вышли из аккаунта."
    })


@require_GET
def current_user(request):
    """Получение информации о текущем пользователе."""

    if not request.user.is_authenticated:
        return JsonResponse(
            {"detail": "Необходима авторизация."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    return JsonResponse({
        "id": request.user.id,
        "email": request.user.email,
        "display_name": request.user.display_name
    })
