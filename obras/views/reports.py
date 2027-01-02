import csv

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render

from ..models import Job, Proposal
from ..queries import financial_rows
from ..services.reports import financial_summary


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

    for proposal in rows:
        writer.writerow(
            [
                safe(proposal.job.name),
                safe(proposal.job.client),
                safe(proposal.title),
                proposal.label,
                *[
                    f"{v:.2f}".replace(".", ",")
                    for v in (
                        proposal.net_total,
                        proposal.paid,
                        proposal.balance
                        if proposal.status == Proposal.Status.APPROVED
                        else 0,
                        proposal.overdue,
                        proposal.refund_due,
                        proposal.total,
                        proposal.returned,
                    )
                ],
            ]
        )
    return response


@login_required
def dashboard(request, pk=None, export=False):
    jobs = Job.objects.filter(owner=request.user).order_by("archived", "-id")
    job = get_object_or_404(jobs, pk=pk) if pk is not None else None
    rows = financial_rows([job] if job else jobs.filter(archived=False))
    if export:
        return csv_response(rows)
    active_jobs = [item for item in jobs if not item.archived]
    base = job.base if job else sum(item.base for item in active_jobs)
    return render(
        request,
        "jobs/dashboard.html",
        dict(
            jobs=jobs,
            active_jobs=active_jobs,
            job=job,
            rows=rows,
            **financial_summary(rows, base),
        ),
    )
