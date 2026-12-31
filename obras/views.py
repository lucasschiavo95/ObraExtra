import csv
import uuid
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.core.cache import cache
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from .models import Job, Proposal, token
from .forms import JobForm, ExtraForm, Decision, PaymentForm


def auth(request, signup=False):
    if request.user.is_authenticated:
        return redirect("/")
    key = "attempts:" + request.META.get("REMOTE_ADDR", "")
    if request.method == "POST":
        cache.add(key, 0, 300)
        if cache.incr(key) > 25:
            return HttpResponse("Muitas tentativas. Aguarde cinco minutos.", status=429)
    data = request.POST if request.method == "POST" else None
    form = UserCreationForm(data) if signup else AuthenticationForm(request, data)
    if form.is_valid():
        login(request, form.save() if signup else form.get_user())
        return redirect("/")
    return render(request, "auth.html", {"form": form, "signup": signup})


def owned(request, pk):
    return get_object_or_404(Proposal, job__owner=request.user, pk=pk)


@login_required
def dashboard(request, pk=None, export=False):
    jobs = Job.objects.filter(owner=request.user).order_by("archived", "-id")
    job = get_object_or_404(jobs, pk=pk) if pk else None
    rows = (
        Proposal.objects.filter(job__in=[job] if job else jobs.filter(archived=False))
        .select_related("job")
        .prefetch_related("payments")
        .order_by("-id")
    )
    if export:
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="adicionais.csv"'
        response.write("\ufeff")
        writer = csv.writer(response, delimiter=";")
        writer.writerow(
            ["Obra", "Cliente", "Serviço", "Situação", "Total", "Recebido", "A receber"]
        )

        def safe(value):
            return (
                "'" + value
                if value.lstrip().startswith(("=", "+", "-", "@"))
                else value
            )

        for x in rows:
            writer.writerow(
                [
                    safe(x.job.name),
                    safe(x.job.client),
                    safe(x.title),
                    x.label,
                    *[
                        f"{v:.2f}".replace(".", ",")
                        for v in (
                            x.total,
                            x.paid,
                            x.balance if x.status == "Aprovado" else 0,
                        )
                    ],
                ]
            )
        return response
    pending = due = paid = 0
    for x in rows:
        if x.status == "Pendente":
            pending += x.total
        elif x.status == "Aprovado":
            due += x.balance
            paid += x.paid
    base = job.base if job else sum(x.base for x in jobs if not x.archived)
    return render(
        request,
        "dashboard.html",
        dict(
            jobs=jobs,
            job=job,
            rows=rows,
            pending=pending,
            due=due,
            paid=paid,
            base=base,
            total=base + due + paid,
            approved=due + paid,
        ),
    )


@login_required
@transaction.atomic
def create(request, job_id=None, previous=None):
    job = (
        get_object_or_404(Job, owner=request.user, pk=job_id, archived=False)
        if job_id
        else None
    )
    old = None
    initial = {}
    if previous:
        old = get_object_or_404(
            Proposal,
            job=job,
            pk=previous,
            status__in=["Pendente", "Recusado"],
            revision=None,
        )
        initial = {k: getattr(old, k) for k in ExtraForm.Meta.fields}
    form = (ExtraForm if job else JobForm)(
        request.POST if request.method == "POST" else None, initial=initial
    )
    if form.is_valid():
        obj = form.save(commit=False)
        if job:
            obj.job = job
            obj.previous = old
            if old and old.status == "Pendente":
                old.status = "Substituído"
                old.decided = timezone.now()
                old.save()
            obj.save()
            return redirect("detail", obj.pk)
        obj.owner = request.user
        obj.save()
        return redirect("job", obj.pk)
    return render(request, "create.html", dict(form=form, job=job, old=old))


@login_required
@require_POST
@transaction.atomic
def archive(request, pk):
    job = get_object_or_404(Job, pk=pk, owner=request.user)
    if not job.archived and any(
        x.label in ["Pendente", "Aprovado"] for x in job.extras.all()
    ):
        messages.error(
            request, "Resolva propostas e recebimentos pendentes antes de arquivar."
        )
        return redirect("job", pk)
    job.archived = not job.archived
    job.save()
    return redirect("/")


@login_required
@transaction.atomic
def detail(request, pk):
    x = owned(request, pk)
    form = PaymentForm(initial={"receipt": uuid.uuid4(), "value": x.balance})
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "revoke":
            x.token = token()
            x.save()
            messages.success(request, "Link anterior desativado.")
        elif action == "cancel" and x.status == "Pendente":
            x.status = "Cancelado"
            x.decided = timezone.now()
            x.save()
        elif action == "pay" and x.label == "Aprovado":
            form = PaymentForm(request.POST)
            if form.is_valid():
                if form.cleaned_data["value"] > x.balance:
                    form.add_error("value", "O valor ultrapassa o saldo.")
                else:
                    payment = form.save(commit=False)
                    payment.proposal = x
                    payment.save()
                    messages.success(request, "Recebimento registrado.")
                    return redirect("detail", pk)
        else:
            messages.error(request, "A proposta mudou. Confira o estado atual.")
        if action != "pay":
            return redirect("detail", pk)
    link = request.build_absolute_uri(reverse("public", args=[x.token]))
    return render(request, "proposal.html", dict(x=x, link=link, form=form))


@never_cache
@transaction.atomic
def public(request, code):
    x = get_object_or_404(Proposal, token=code)
    form = Decision(request.POST if request.method == "POST" else None)
    if x.status == "Pendente" and form.is_valid():
        x.status = form.cleaned_data["action"]
        x.signer = form.cleaned_data["signer"]
        x.note = form.cleaned_data["note"]
        x.decided = timezone.now()
        x.save()
        return redirect("public", code)
    return render(request, "proposal.html", dict(x=x, form=form, public=True))
