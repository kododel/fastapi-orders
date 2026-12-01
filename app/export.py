"""Выгрузка заявок в CSV.

CSV нужен там, где Excel уже неудобен: бухгалтерия, Google Sheets, BI.
Разделитель «;» и BOM в начале файла, чтобы Excel из коробки открыл
кириллицу и не склеил колонки.
"""

from __future__ import annotations

import csv
import io
from datetime import datetime
from decimal import Decimal

from app.models import Order

HEADERS = ["ID", "Дата", "Клиент", "Контакт", "Описание", "Сумма", "Источник", "Статус"]


def _date(value: datetime) -> str:
    return value.strftime("%d.%m.%Y %H:%M")


def orders_to_csv(orders: list[Order]) -> str:
    """Возвращает CSV с BOM. Суммы и даты уже в человеческом виде."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\n")
    writer.writerow(HEADERS)
    for order in orders:
        amount = order.amount if isinstance(order.amount, Decimal) else Decimal(str(order.amount))
        writer.writerow(
            [
                order.public_id,
                _date(order.created_at),
                order.client_name,
                order.contact,
                order.description.replace("\n", " "),
                f"{amount:.2f}",
                order.source,
                order.status,
            ]
        )
    return "\ufeff" + buffer.getvalue()
