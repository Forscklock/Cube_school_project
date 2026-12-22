"""Расчёт себестоимости."""
from fastapi import APIRouter

from app.schemas import CostRequest, CostResponse

router = APIRouter(prefix="/cost", tags=["cost"])


@router.post("", response_model=CostResponse)
def calculate_cost(payload: CostRequest):
    ingredients_total = sum(i.price_per_ml * i.ml for i in payload.items)
    if ingredients_total <= 0:
        # чтобы не делить на ноль при нулевом объёме
        cost_per_unit = payload.packaging_per_unit
    else:
        cost_per_unit = ingredients_total / payload.batch_volume_ml + payload.packaging_per_unit

    price_per_unit = cost_per_unit * (1 + payload.margin_percent / 100)

    return CostResponse(
        ingredients_cost=round(ingredients_total, 2),
        cost_per_ml=round(ingredients_total / payload.batch_volume_ml, 2),
        cost_per_unit=round(cost_per_unit, 2),
        price_per_unit=round(price_per_unit, 2),
    )
