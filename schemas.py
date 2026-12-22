"""Pydantic-схемы запросов/ответов."""
from typing import List, Optional

from pydantic import BaseModel, Field


# ---------- Notes ----------
class NoteBase(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    family: str = ""
    description: str = ""
    intensity: int = Field(default=5, ge=1, le=10)


class NoteCreate(NoteBase):
    pass


class NoteUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=128)
    family: Optional[str] = None
    description: Optional[str] = None
    intensity: Optional[int] = Field(default=None, ge=1, le=10)


class NoteRead(NoteBase):
    id: int

    model_config = {"from_attributes": True}


# ---------- Compose ----------
class ComposeIngredient(BaseModel):
    note_id: int
    percent: float = Field(gt=0, le=100)


class ComposeRequest(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    ingredients: List[ComposeIngredient] = Field(min_length=1)


class ComposeResponse(BaseModel):
    name: str
    total_percent: float
    score: int                # 0..100
    verdict: str              # например: «Сбалансированная композиция»
    warnings: List[str]


# ---------- Cost ----------
class CostItem(BaseModel):
    name: str = Field(min_length=1)
    price_per_ml: float = Field(gt=0)   # закупочная цена за 1 мл
    ml: float = Field(gt=0)             # расход на партию


class CostRequest(BaseModel):
    batch_volume_ml: float = Field(gt=0)
    packaging_per_unit: float = Field(default=0, ge=0)
    margin_percent: float = Field(default=100, ge=0)
    items: List[CostItem] = Field(min_length=1)


class CostResponse(BaseModel):
    ingredients_cost: float
    cost_per_ml: float
    cost_per_unit: float
    price_per_unit: float


# ---------- Forecast ----------
class ForecastRequest(BaseModel):
    sales: List[float] = Field(min_length=2)   # продажи по периодам
    periods: int = Field(default=3, ge=1, le=24)
    seasonality: Optional[List[float]] = None  # коэффициенты сезонности (напр. 4 для кварталов)


class ForecastResponse(BaseModel):
    method: str
    history: List[float]
    forecast: List[float]
    seasonality: Optional[List[float]] = None


# ---------- Unit Economics (модель «Куб») ----------
class KitComponent(BaseModel):
    name: str = Field(min_length=1)
    qty_per_unit: float = Field(gt=0)
    price_per_unit: float = Field(gt=0)


class UnitEconomicsRequest(BaseModel):
    """Юнит-экономика набора. Денежные суммы в рублях.

    Значения по умолчанию — из финансовой модели «Куб» (2026–2030):
    цена 2 500 ₽, состав набора 1 400 ₽, комиссия площадок 12%,
    доставка 110 ₽/набор, возвраты 1% выручки, НПД 4% с выручки.
    """
    price: float = Field(default=2500.0, gt=0)
    units: int = Field(default=1, ge=1)
    # состав набора: по умолчанию — комплектация «Куб» из модели
    kit: List[KitComponent] = Field(default_factory=lambda: [
        KitComponent(name="Парфюмерные концентраты (4 шт)", qty_per_unit=4, price_per_unit=160),
        KitComponent(name="Бесспиртовая база MMB (30 мл)", qty_per_unit=30, price_per_unit=6),
        KitComponent(name="Флакон, пипетки и воронка", qty_per_unit=1, price_per_unit=260),
        KitComponent(name="Коробка и карточки рецептов", qty_per_unit=1, price_per_unit=320),
    ])
    # постоянные расходы периода, руб. (по умолчанию 0 — как в модели владелец без зарплат)
    overhead_total: float = Field(default=0, ge=0)        # общепроизводственные расходы
    depreciation_total: float = Field(default=0, ge=0)    # амортизация
    advertising_total: float = Field(default=0, ge=0)     # реклама в соцсетях
    admin_total: float = Field(default=0, ge=0)           # административные расходы
    # переменные на единицу
    commission_rate: float = Field(default=0.12, ge=0, le=1)   # комиссии площадок, доля выручки
    delivery_per_unit: float = Field(default=110.0, ge=0)      # доставка заказа, ₽/набор
    return_rate: float = Field(default=0.01, ge=0, le=1)       # обработка возвратов, доля выручки
    # налоги
    tax_rate: float = Field(default=0.04, ge=0, le=1)          # НПД — с выручки


class UnitEconomicsResponse(BaseModel):
    revenue: float
    materials_cost: float
    gross_profit: float
    commercial_cost: float          # комиссии + доставка + возвраты + реклама
    overhead_cost: float            # ОПР + амортизация
    admin_cost: float
    profit_before_tax: float        # прибыль от продаж
    tax: float                      # НПД с выручки
    net_profit: float
    # на единицу продукции
    per_unit: dict
    margins: dict                   # gross / operating / net margin, доли
    breakeven_units: float          # точка безубыточности, шт.
