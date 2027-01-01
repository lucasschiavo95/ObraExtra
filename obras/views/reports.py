import csv

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render

from ..models import Job, Proposal


def csv_response(rows):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="adicionais.csv"'
    response.write("\ufeff")
    writer = csv.writer(response, delimiter=";")
    writer.writerow(
        [
            "Obra",
            "Cliente",
            "Serviço",
            "Situação",
            "Total",
            "Recebido",
            "A receber",
            "Vencido",
            "A devolver",
            "Total original",
            "Devolvido",
        ]
    )

    def safe(value):
        return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value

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
                        x.net_total,
                        x.paid,
                        x.balance if x.status == "Aprovado" else 0,
                        x.overdue,
                        x.refund_due,
                        x.total,
                        x.returned,
                    )
                ],
            ]
        )
    return response


def financial_summary(rows, base):
    pending = due = paid = approved = overdue = refund_due = 0
    for x in rows:
        if x.label == "Pendente":
            pending += x.total
        elif x.status == "Aprovado":
            approved += x.net_total
            overdue += x.overdue
            refund_due += x.refund_due
            due += x.balance
            paid += x.paid
    return dict(
        base=base,
        pending=pending,
        due=due,
        paid=paid,
        approved=approved,
        overdue=overdue,
        refund_due=refund_due,
        total=base + approved,
    )


@login_required
def dashboard(request, pk=None, export=False):
    jobs = Job.objects.filter(owner=request.user).order_by("archived", "-id")
    job = get_object_or_404(jobs, pk=pk) if pk is not None else None
    rows = (
        Proposal.objects.filter(job__in=[job] if job else jobs.filter(archived=False))
        .select_related("job")
        .defer("confirmation")
        .prefetch_related("payments", "adjustments", "refunds")
        .order_by("-id")
    )
    if export:
        return csv_response(rows)
    base = job.base if job else sum(x.base for x in jobs if not x.archived)
    return render(
        request,
        "dashboard.html",
        dict(
            jobs=jobs,
            job=job,
            rows=rows,
            **financial_summary(rows, base),
        ),
    )
