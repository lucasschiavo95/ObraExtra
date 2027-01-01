from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from ..forms.payments import VoidForm
from ..models import Payment
from ..services.payments import void_receipt


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def void(request, pk, payment_id):
    payment = get_object_or_404(
        Payment.objects.select_related("proposal__job").defer("proposal__confirmation"),
        pk=payment_id,
        proposal_id=pk,
        proposal__job__owner=request.user,
    )
    if payment.voided_at or payment.proposal.job.archived:
        messages.error(request, "Lançamento já anulado ou obra arquivada.")
        return redirect("detail", pk)
    form = VoidForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        if void_receipt(
            owner=request.user,
            proposal_id=pk,
            payment_id=payment_id,
            reason=form.cleaned_data["reason"],
        ):
            messages.success(request, "Lançamento anulado. O saldo foi atualizado.")
        else:
            messages.error(request, "O lançamento mudou. Confira o saldo.")
        return redirect("detail", pk)
    return render(request, "proposals/void.html", {"payment": payment, "form": form})
