from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers
from rest_framework.fields import empty

from .models import Profile

User = get_user_model()


def _validar_password(password, user=None):
    try:
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError(list(exc.messages))


class PerfilSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = Profile
        fields = ["role", "role_display", "telefono", "comunidad_sector"]


class PerfilPropioSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = Profile
        fields = ["role", "role_display", "telefono", "comunidad_sector"]
        read_only_fields = ["role"]


class RegistroSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True, style={"input_type": "password"}
    )
    email = serializers.EmailField(required=True)
    first_name = serializers.CharField(max_length=30, required=True)
    last_name = serializers.CharField(max_length=30, required=True)

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "password"]
        read_only_fields = ["id"]

    def validate_password(self, value):
        _validar_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)


class UsuarioSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=False,
        style={"input_type": "password"},
    )
    profile = PerfilSerializer(required=False)
    groups = serializers.PrimaryKeyRelatedField(
        queryset=Group.objects.all(), many=True, required=False
    )
    groups_nombres = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "is_active",
            "is_staff",
            "is_superuser",
            "date_joined",
            "password",
            "profile",
            "groups",
            "groups_nombres",
        ]
        read_only_fields = [
            "id",
            "is_superuser",
            "date_joined",
            "groups_nombres",
        ]

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_groups_nombres(self, obj):
        return [grupo.name for grupo in obj.groups.all()]

    def validate(self, attrs):
        request = self.context.get("request")
        es_superusuario = bool(request and request.user.is_superuser)

        if self.instance is None:
            if not attrs.get("password"):
                raise serializers.ValidationError(
                    {"password": "La contraseña es obligatoria."}
                )
            if attrs.get("is_staff") and not es_superusuario:
                raise serializers.ValidationError(
                    {"is_staff": "Solo un superusuario puede asignar is_staff."}
                )
        else:
            nuevo_is_staff = attrs.get("is_staff")
            if (
                "is_staff" in attrs
                and nuevo_is_staff != self.instance.is_staff
                and not es_superusuario
            ):
                raise serializers.ValidationError(
                    {"is_staff": "Solo un superusuario puede modificar is_staff."}
                )

        if attrs.get("password"):
            _validar_password(attrs["password"], user=self.instance)

        return attrs

    def _actualizar_perfil(self, user, profile_data):
        if not profile_data:
            return
        profile = getattr(user, "profile", None)
        if profile is None:
            profile = Profile.objects.create(user=user)
        for attr, value in profile_data.items():
            setattr(profile, attr, value)
        profile.save()

    def create(self, validated_data):
        password = validated_data.pop("password")
        profile_data = validated_data.pop("profile", {})
        groups = validated_data.pop("groups", None)

        user = User.objects.create_user(password=password, **validated_data)
        if groups is not None:
            user.groups.set(groups)
        self._actualizar_perfil(user, profile_data)
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        profile_data = validated_data.pop("profile", None)
        groups = validated_data.pop("groups", empty)

        if password:
            instance.set_password(password)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if groups is not empty:
            instance.groups.set(groups)
        if profile_data is not None:
            self._actualizar_perfil(instance, profile_data)
        return instance


class MeSerializer(serializers.ModelSerializer):
    profile = PerfilPropioSerializer(required=False)
    groups = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    groups_nombres = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "is_active",
            "is_staff",
            "is_superuser",
            "profile",
            "groups",
            "groups_nombres",
        ]
        read_only_fields = [
            "id",
            "username",
            "is_active",
            "is_staff",
            "is_superuser",
            "groups",
            "groups_nombres",
        ]

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_groups_nombres(self, obj):
        return [grupo.name for grupo in obj.groups.all()]

    def update(self, instance, validated_data):
        profile_data = validated_data.pop("profile", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if profile_data:
            profile = instance.profile
            for attr, value in profile_data.items():
                setattr(profile, attr, value)
            profile.save()
        return instance


class GrupoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ["id", "name"]
