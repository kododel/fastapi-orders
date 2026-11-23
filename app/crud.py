from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Order, OrderStatus

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    OrderStatus.new.value: {OrderStatus.in_progress.value, OrderStatus.cancelled.value},
    OrderStatus.in_progress.value: {OrderStatus.done.value, OrderStatus.cancelled.value},
    OrderStatus.done.value: set(),
    OrderStatus.cancelled.value: set(),
}


def create_order(db: Session, data: dict) -> Order:
    order = Order(**data)
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def get_order(db: Session, public_id: str) -> Order | None:
    return db.scalar(select(Order).where(Order.public_id == public_id))


def list_orders(
    db: Session,
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Order], int]:
    query = select(Order)
    count_query = select(func.count()).select_from(Order)
    if status:
        query = query.where(Order.status == status)
        count_query = count_query.where(Order.status == status)
    total = db.scalar(count_query) or 0
    items = list(
        db.scalars(query.order_by(Order.created_at.desc()).limit(limit).offset(offset))
    )
    return items, total


def change_status(db: Session, order: Order, new_status: str) -> Order:
    current = order.status
    if new_status == current:
        return order
    allowed = ALLOWED_TRANSITIONS.get(current, set())
    if new_status not in allowed:
        raise ValueError(f"Нельзя перевести заказ из {current} в {new_status}")
    order.status = new_status
    db.commit()
    db.refresh(order)
    return order


def stats(db: Session) -> dict:
    total = db.scalar(select(func.count()).select_from(Order)) or 0
    rows = db.execute(select(Order.status, func.count()).group_by(Order.status)).all()
    total_amount = db.scalar(select(func.coalesce(func.sum(Order.amount), 0))) or Decimal("0")
    return {
        "total": total,
        "by_status": {status: count for status, count in rows},
        "total_amount": Decimal(total_amount),
    }
