from rest_framework import permissions


def _es_staff(request):
    return bool(
        request.user
        and request.user.is_authenticated
        and request.user.is_staff
    )


class EsGestor(permissions.BasePermission):
    """Permite el acceso solo a usuarios staff autenticados."""

    message = "Se requiere un usuario staff autenticado."

    def has_permission(self, request, view):
        return _es_staff(request)


class EsGestorOLecturaPublica(permissions.BasePermission):
    """Lectura pública; escritura solo para usuarios staff."""

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return _es_staff(request)


class ParticipacionCiudadanaPermission(permissions.BasePermission):
    """Lectura pública, creación ciudadana y moderación solo para staff."""

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        if request.method == "POST" and getattr(view, "action", None) == "create":
            return True
        return _es_staff(request)
