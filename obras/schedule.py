"""Parcelas mensais em centavos, ancoradas no dia do primeiro vencimento."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from django.utils import timezone


@dataclass(frozen=True)
class Installment:
    number: int
    due: date
    amount: Decimal
    remaining: Decimal
    late: bool


def installments(proposal):
    first = proposal.first_due
    if not first:
        return []
    today = timezone.localdate()
    paid = proposal.paid
    total = proposal.net_total
    cents, remainder = divmod(int(proposal.total * 100), proposal.parts)
    result = []
    for index in range(proposal.parts):
        if total <= 0:
            break
        offset, month = divmod(first.month - 1 + index, 12)
        year = first.year + offset
        month += 1
        due = date(year, month, min(first.day, monthrange(year, month)[1]))
        # Reduções abatem as últimas parcelas. Recebimentos quitam as primeiras.
        amount = min(total, Decimal(cents + int(index < remainder)) / 100)
        remaining = max(amount - paid, 0)
        paid = max(paid - amount, 0)
        total -= amount
        result.append(
            Installment(
                index + 1, due, amount, remaining, due < today and remaining > 0
            )
        )
    return result
