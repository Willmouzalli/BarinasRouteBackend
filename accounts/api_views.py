from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models import Q
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import RetrieveUpdateAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import EsGestor

from .serializers import (
    GrupoSerializer,
    MeSerializer,
    RegistroSerializer,
    UsuarioSerializer,
)

User = get_user_model()


class RegistroView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=RegistroSerializer, responses={201: RegistroSerializer})
    def post(self, request):
        serializer = RegistroSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = serializer.save()
        return Response(
            RegistroSerializer(usuario).data, status=status.HTTP_201_CREATED
        )


@extend_schema_view(
    get=extend_schema(responses=MeSerializer),
    patch=extend_schema(request=MeSerializer, responses=MeSerializer),
)
class MeView(RetrieveUpdateAPIView):
    serializer_class = MeSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return self.request.user


class UsuarioViewSet(viewsets.ModelViewSet):
    serializer_class = UsuarioSerializer
    permission_classes = [EsGestor]

    def get_queryset(self):
        queryset = (
            User.objects.select_related("profile")
            .prefetch_related("groups")
            .order_by("username")
        )
        if not self.request.user.is_superuser:
            queryset = queryset.filter(is_superuser=False)

        params = self.request.query_params
        search = params.get("search")
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(email__icontains=search)
            )

        for param, field in (("is_active", "is_active"), ("is_staff", "is_staff")):
            value = params.get(param)
            if value is not None:
                normalized = value.strip().lower()
                if normalized in ("true", "1"):
                    queryset = queryset.filter(**{field: True})
                elif normalized in ("false", "0"):
                    queryset = queryset.filter(**{field: False})

        return queryset

    def perform_destroy(self, instance):
        if instance == self.request.user:
            raise ValidationError({"detail": "No puedes eliminar tu propio usuario."})
        if instance.is_superuser and not self.request.user.is_superuser:
            raise PermissionDenied("Solo un superusuario puede eliminar superusuarios.")
        instance.delete()


class GrupoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Group.objects.all().order_by("name")
    serializer_class = GrupoSerializer
    permission_classes = [EsGestor]
