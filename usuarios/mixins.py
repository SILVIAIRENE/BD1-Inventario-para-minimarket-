from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.shortcuts import redirect


class PermisoRequeridoMixin(LoginRequiredMixin, PermissionRequiredMixin):
    raise_exception = True

    def handle_no_permission(self):
        usuario = self.request.user
        if usuario.is_authenticated and not usuario.es_admin and usuario.has_perm("ventas.registrar_venta"):
            return redirect("ventas:vender")
        return super().handle_no_permission()
