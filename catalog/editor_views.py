from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.db.models import Prefetch
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import AllowAny, BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Machine, MachineStatus, TechnicalCharacteristic
from .serializers import DraftSerializer, EditorCredentialsSerializer, MachineListSerializer


EDITOR_GROUP = "Editors"


def is_editor(user):
    return user is not None and user.is_authenticated and user.groups.filter(
        name=EDITOR_GROUP
    ).exists()


class IsEditor(BasePermission):
    def has_permission(self, request, view):
        return is_editor(request.user)


@method_decorator(never_cache, name="dispatch")
@method_decorator(csrf_protect, name="dispatch")
class EditorSessionView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [AllowAny]

    def get(self, request):
        return self.session_data(request)

    def post(self, request):
        credentials = EditorCredentialsSerializer(data=request.data)
        credentials.is_valid(raise_exception=True)
        user = authenticate(request, **credentials.validated_data)
        if not is_editor(user):
            return Response(
                {"detail": "Проверьте имя пользователя и пароль редактора."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        login(request, user)
        return self.session_data(request)

    def delete(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @staticmethod
    def session_data(request):
        return Response({
            "username": request.user.get_username() if is_editor(request.user) else None,
            "csrfToken": get_token(request),
        })


class EditorDraftMixin:
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsEditor]
    serializer_class = DraftSerializer

    @method_decorator(never_cache)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

    def get_queryset(self):
        return Machine.objects.filter(owner=self.request.user, status=MachineStatus.DRAFT)


class DraftListView(EditorDraftMixin, ListCreateAPIView):
    def get_queryset(self):
        return super().get_queryset().select_related("category", "manufacturer").order_by(
            "model_name", "pk"
        )

    def get_serializer_class(self):
        if self.request.method in ("GET", "HEAD"):
            return MachineListSerializer
        return super().get_serializer_class()

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class DraftDetailView(EditorDraftMixin, RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "put", "delete", "head", "options"]

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.method in ("PUT", "DELETE"):
            return queryset.select_for_update()
        return queryset.prefetch_related(
            Prefetch("characteristics", queryset=TechnicalCharacteristic.objects.order_by("pk"))
        )

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)
