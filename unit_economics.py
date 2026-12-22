"""Юнит-экономика набора по финансовой модели «Куб» (2026–2030)."""
from fastapi import APIRouter

from app.schemas import UnitEconomicsRequest, UnitEconomicsResponse

router = APIRouter(prefix="/unit-economics", tags=["unit-economics"])


@router.post("", response_model=UnitEconomicsResponse)
def unit_economics(payload: UnitEconomicsRequest):
    u = payload.units
    revenue = payload.price * u

    materials_unit = sum(c.qty_per_unit * c.price_per_unit for c in payload.kit)
    materials = materials_unit * u

    commission = payload.commission_rate * revenue
    delivery = payload.delivery_per_unit * u
    returns = payload.return_rate * revenue
    advertising = payload.advertising_total
    commercial = commission + delivery + returns + advertising

    overhead = payload.overhead_total + payload.depreciation_total
    admin = payload.admin_total

    profit_before_tax = revenue - materials - commercial - overhead - admin
    tax = payload.tax_rate * revenue          # НПД начисляется с выручки, а не с прибыли
    net_profit = profit_before_tax - tax

    # точка безубыточности: постоянные / маржинальный доход на единицу
    contribution_unit = (payload.price * (1 - payload.commission_rate - payload.return_rate)
                         - materials_unit - payload.delivery_per_unit)
    fixed = overhead + admin + advertising
    breakeven = fixed / contribution_unit if contribution_unit > 0 else float("inf")

    gross = revenue - materials

    return UnitEconomicsResponse(
        revenue=round(revenue, 2),
        materials_cost=round(materials, 2),
        gross_profit=round(gross, 2),
        commercial_cost=round(commercial, 2),
        overhead_cost=round(overhead, 2),
        admin_cost=round(admin, 2),
        profit_before_tax=round(profit_before_tax, 2),
        tax=round(tax, 2),
        net_profit=round(net_profit, 2),
        per_unit={
            "materials": round(materials_unit, 2),
            "commission": round(payload.commission_rate * payload.price, 2),
            "delivery": round(payload.delivery_per_unit, 2),
            "returns": round(payload.return_rate * payload.price, 2),
            "tax": round(payload.tax_rate * payload.price, 2),
            "net_profit": round(net_profit / u, 2),
        },
        margins={
            "gross": round(gross / revenue, 4) if revenue else 0,
            "operating": round(profit_before_tax / revenue, 4) if revenue else 0,
            "net": round(net_profit / revenue, 4) if revenue else 0,
        },
        breakeven_units=round(breakeven, 1) if breakeven != float("inf") else -1,
    )
