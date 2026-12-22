"""Прогноз продаж: линейный тренд, опционально с сезонностью.

Сезонность по умолчанию из модели «Куб» (план 2027 г., 334 набора):
Q1 80, Q2 68, Q3 62, Q4 124 → коэффициенты к среднеквартальному объёму.
"""
from fastapi import APIRouter

from app.schemas import ForecastRequest, ForecastResponse

router = APIRouter(prefix="/forecast", tags=["forecast"])

# 80/83.5, 68/83.5, 62/83.5, 124/83.5 — нормированы так, что среднее = 1
KUB_QUARTERLY_SEASONALITY = [0.9581, 0.8144, 0.7425, 1.4850]


@router.post("", response_model=ForecastResponse)
def forecast_sales(payload: ForecastRequest):
    sales = payload.sales
    n = len(sales)
    seasonality = payload.seasonality

    # линейный тренд методом наименьших квадратов: y = a + b*x
    mean_x = (n - 1) / 2
    mean_y = sum(sales) / n
    denom = sum((x - mean_x) ** 2 for x in range(n))
    b = sum((x - mean_x) * (y - mean_y) for x, y in enumerate(sales)) / denom
    a = mean_y - b * mean_x

    method = "linear_trend"
    if seasonality:
        # десезонализуем историю, строим тренд на ней, затем возвращаем сезонность
        m = len(seasonality)
        deseason = [y / seasonality[i % m] for i, y in enumerate(sales)]
        mean_yds = sum(deseason) / n
        b_ds = sum((x - mean_x) * (deseason[x] - mean_yds) for x in range(n)) / denom
        a_ds = mean_yds - b_ds * mean_x
        forecast = [
            max(0.0, round((a_ds + b_ds * (n + k)) * seasonality[k % m], 2))
            for k in range(payload.periods)
        ]
        method = "seasonal_trend"
    else:
        forecast = [max(0.0, round(a + b * (n + k), 2)) for k in range(payload.periods)]

    return ForecastResponse(
        method=method,
        history=sales,
        forecast=forecast,
        seasonality=seasonality,
    )


@router.get("/seasonality", tags=["forecast"])
def get_default_seasonality():
    """Сезонные коэффициенты «Куба» по кварталам (Q1–Q4) из плана продаж 2027 г."""
    return {
        "source": "Финансовая модель «Куб», план 2027 г. (80/68/62/124 набора)",
        "coefficients": KUB_QUARTERLY_SEASONALITY,
    }
