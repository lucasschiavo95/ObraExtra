"""Consulta operacional sem rotas de edição de dados comerciais."""

from django.contrib.admin import AdminSite, ModelAdmin, register
from django.contrib.auth.models import User
from django.shortcuts import redirect

from .models import Job, Payment, Proposal


class OperationsSite(AdminSite):
    site_header = "ObraExtra · Administração"
    site_title = "ObraExtra"
    index_title = "Consulta operacional"
    enable_nav_sidebar = False

    def has_permission(self, request):
        return super().has_permission(request) and request.user.is_superuser

    def login(self, request, extra_context=None):
        # Reutiliza o login da aplicação e o limite de tentativas.
        return redirect("dashboard" if request.user.is_authenticated else "login")


operations = OperationsSite(name="operations")


class ReadOnlyAdmin(ModelAdmin):
    actions = None
    list_display_links = None
    list_per_page = 30

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return obj is None and operations.has_permission(request)

    def get_urls(self):
        # Expõe apenas a lista, sem páginas de registro ou histórico.
        from django.urls import path

        return [
            path(
                "",
                self.admin_site.admin_view(self.changelist_view),
                name=f"{self.opts.app_label}_{self.opts.model_name}_changelist",
            )
        ]


@register(User, site=operations)
class AccountAdmin(ReadOnlyAdmin):
    list_display = ("username", "date_joined", "last_login", "is_active")
    search_fields = ("username",)


@register(Job, site=operations)
class JobAdmin(ReadOnlyAdmin):
    list_display = ("id", "name", "owner", "client", "base", "archived")
    list_select_related = ("owner",)
    search_fields = ("name", "owner__username", "client")
    list_filter = ("archived",)


@register(Proposal, site=operations)
class ProposalAdmin(ReadOnlyAdmin):
    def get_queryset(self, request):
        return super().get_queryset(request).defer("confirmation")

    list_display = ("id", "title", "job", "status", "created", "decided")
    list_select_related = ("job",)
    search_fields = ("title", "job__name", "job__owner__username")
    list_filter = ("status",)


@register(Payment, site=operations)
class PaymentAdmin(ReadOnlyAdmin):
    list_display = ("id", "proposal_id", "value", "method", "created", "voided_at")
    search_fields = ("proposal__title", "proposal__job__name")
    list_filter = ("method",)
