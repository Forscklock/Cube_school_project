import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # trigger lifespan -> seed
        yield c


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_index(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Cubebusiness lab" in r.text      # новый интерфейс-конструктор
    assert "catalog" in r.text               # каталог нот встроен в страницу


def test_demo_page(client):
    r = client.get("/demo")
    assert r.status_code == 200
    assert "AromaBusiness Lab" in r.text       # старая API-демо сохранена


def test_notes_seeded_and_crud(client):
    notes = client.get("/api/notes").json()
    assert len(notes) >= 5

    created = client.post("/api/notes", json={"name": "Тест", "family": "тест", "intensity": 5})
    assert created.status_code == 201, created.text
    nid = created.json()["id"]

    # дубликат -> 409
    dup = client.post("/api/notes", json={"name": "Тест"})
    assert dup.status_code == 409

    upd = client.put(f"/api/notes/{nid}", json={"description": "обновлено"})
    assert upd.status_code == 200 and upd.json()["description"] == "обновлено"

    assert client.delete(f"/api/notes/{nid}").status_code == 204
    assert client.get(f"/api/notes/{nid}").status_code == 404


def test_compose(client):
    notes = client.get("/api/notes").json()
    ids = [n["id"] for n in notes[:3]]
    r = client.post("/api/compose", json={
        "name": "Тест-аккорд",
        "ingredients": [{"note_id": i, "percent": 30} for i in ids],
    })
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total_percent"] == 90
    assert body["warnings"]  # 90% -> предупреждение про остаток

    over = client.post("/api/compose", json={
        "name": "x",
        "ingredients": [{"note_id": ids[0], "percent": 80}, {"note_id": ids[1], "percent": 40}],
    })
    assert over.status_code == 422


def test_cost(client):
    r = client.post("/api/cost", json={
        "batch_volume_ml": 500,
        "packaging_per_unit": 50,
        "margin_percent": 100,
        "items": [{"name": "Масло", "price_per_ml": 2.5, "ml": 100}],
    })
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["ingredients_cost"] == 250
    assert b["cost_per_unit"] == 50.5      # 250/500 + 50
    assert b["price_per_unit"] == 101.0


def test_forecast(client):
    r = client.post("/api/forecast", json={"sales": [10, 12, 14], "periods": 2})
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["forecast"]) == 2
    assert body["forecast"][0] > 14  # растущий тренд


def test_unit_economics_matches_kub_model_2027(client):
    """Сверка с финансовой моделью «Куб», итоги 2027 г."""
    r = client.post("/api/unit-economics", json={
        "price": 2500, "units": 334,
        "overhead_total": 16000, "depreciation_total": 10800,
        "advertising_total": 36000, "admin_total": 12000,
        "commission_rate": 0.12, "delivery_per_unit": 110,
        "return_rate": 0.01, "tax_rate": 0.04,
    })
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["revenue"] == 835000
    assert b["materials_cost"] == 467600          # 1400 ₽/набор × 334
    assert b["commercial_cost"] == 181290         # 100200 + 36740 + 8350 + 36000
    assert b["profit_before_tax"] == 147310       # прибыль от продаж по модели
    assert b["tax"] == 33400                      # НПД 4% с выручки
    assert b["net_profit"] == 113910              # чистая прибыль 2027 г.


def test_unit_economics_defaults(client):
    """Параметры по умолчанию = комплектация «Куб» из модели."""
    r = client.post("/api/unit-economics", json={"price": 2500, "units": 1})
    b = r.json()
    assert b["per_unit"]["materials"] == 1400     # 4×160 + 30×6 + 260 + 320
    assert b["per_unit"]["net_profit"] == 565     # 2500 − 1400 − 300 − 110 − 25 − 100


def test_forecast_seasonal(client):
    # история с ростом и пиком в Q4
    sales = [80, 68, 62, 124, 96, 82, 74, 149]
    seas = [0.9581, 0.8144, 0.7425, 1.4850]
    r = client.post("/api/forecast", json={"sales": sales, "periods": 4, "seasonality": seas})
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["method"] == "seasonal_trend"
    # 4-й прогнозный квартал (индекс 3) — пиковый, как в плане «Куб»
    assert b["forecast"][3] == max(b["forecast"])

    r2 = client.get("/api/forecast/seasonality")
    assert r2.status_code == 200
    assert len(r2.json()["coefficients"]) == 4
