from contextlib import asynccontextmanager
from decimal import Decimal

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db, init_db
from app.export import orders_to_csv
from app.models import OrderStatus
from app.schemas import OrderCreate, OrderList, OrderOut, OrderStatusUpdate, Stats
from app.security import require_api_key


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Orders API",
    version="1.0.0",
    description=(
        "Приём заявок с сайта, Telegram-бота или Avito. "
        "Статусы, фильтры, статистика и защита ключом."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

auth = Depends(require_api_key)


@app.get("/health", tags=["service"])
def health() -> dict:
    return {"status": "ok", "version": "1.0.0"}


@app.get("/", tags=["service"])
def root() -> dict:
    return {"name": "Orders API", "docs": "/docs", "health": "/health"}


@app.post(
    "/api/v1/orders",
    response_model=OrderOut,
    status_code=status.HTTP_201_CREATED,
    tags=["orders"],
    dependencies=[auth],
)
def create_order(payload: OrderCreate, db: Session = Depends(get_db)) -> OrderOut:
    order = crud.create_order(db, payload.model_dump())
    return order


@app.get(
    "/api/v1/orders",
    response_model=OrderList,
    tags=["orders"],
    dependencies=[auth],
)
def list_orders(
    status_filter: OrderStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> OrderList:
    value = status_filter.value if status_filter else None
    items, total = crud.list_orders(db, status=value, limit=limit, offset=offset)
    return OrderList(items=items, total=total, limit=limit, offset=offset)


@app.get("/api/v1/orders/export.csv", tags=["orders"], dependencies=[auth])
def export_orders_csv(db: Session = Depends(get_db)) -> Response:
    items, _ = crud.list_orders(db, limit=10000)
    return Response(
        content=orders_to_csv(items),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="orders.csv"'},
    )


@app.get(
    "/api/v1/orders/{public_id}",
    response_model=OrderOut,
    tags=["orders"],
    dependencies=[auth],
)
def get_order(public_id: str, db: Session = Depends(get_db)) -> OrderOut:
    order = crud.get_order(db, public_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@app.patch(
    "/api/v1/orders/{public_id}/status",
    response_model=OrderOut,
    tags=["orders"],
    dependencies=[auth],
)
def update_status(
    public_id: str,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
) -> OrderOut:
    order = crud.get_order(db, public_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    try:
        return crud.change_status(db, order, payload.status.value)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get(
    "/api/v1/stats",
    response_model=Stats,
    tags=["stats"],
    dependencies=[auth],
)
def get_stats(db: Session = Depends(get_db)) -> Stats:
    data = crud.stats(db)
    return Stats(
        total=data["total"],
        by_status=data["by_status"],
        total_amount=Decimal(data["total_amount"]),
    )
