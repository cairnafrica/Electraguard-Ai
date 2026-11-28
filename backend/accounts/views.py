from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import StaffCredential, User
from .observer_sessions import track_session
from .permissions import require_role


@never_cache
@require_GET
def csrf_token(request):
    return JsonResponse({"csrfToken": get_token(request)})


def legacy_role(user):
    return User.Role.ADMINISTRATOR if user.role == User.Role.COORDINATOR else user.role


@never_cache
@require_POST
@csrf_protect
@transaction.atomic
def sign_in(request):
    # Legacy password-only sign-in is disabled; staff must use /api/v1/auth/staff/sign-in with TOTP.
    return JsonResponse(
        {"detail": "Password-only sign-in is disabled; use two-step verification."},
        status=403,
    )


@never_cache
@api_view(["POST"])
def sign_out(request):
    logout(request)
    return Response(status=204)


@never_cache
@api_view(["GET"])
def current_user(request):
    return Response({"email": request.user.email, "role": legacy_role(request.user)})


@never_cache
@api_view(["GET"])
def workspace(request, role):
    require_role(request.user, role)
    return Response({"email": request.user.email, "role": role, "title": f"{role.label} Workspace"})
