"""Оценка парфюмерной композиции."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Note
from app.schemas import ComposeRequest, ComposeResponse

router = APIRouter(prefix="/compose", tags=["compose"])

# доля семей в типичном аккорде (для проверки баланса)
FAMILY_SHARES = {"цитрусовые": 0.20, "ароматические": 0.15, "цветочные": 0.35,
                 "древесные": 0.15, "сладкие": 0.10, "мускусные": 0.05}


@router.post("", response_model=ComposeResponse)
def evaluate_composition(payload: ComposeRequest, db: Session = Depends(get_db)):
    warnings: list[str] = []
    total = sum(i.percent for i in payload.ingredients)
    if total > 100:
        raise HTTPException(status_code=422, detail=f"Сумма процентов {total:.1f} > 100")

    if total < 100:
        warnings.append(f"Сумма нот {total:.1f}% — не учтено {100 - total:.1f}% (спирт/основа?)")

    family_load: dict[str, float] = {}
    intensity_sum = 0.0
    for ing in payload.ingredients:
        note = db.get(Note, ing.note_id)
        if note is None:
            raise HTTPException(status_code=404, detail=f"Нота id={ing.note_id} не найдена")
        family_load[note.family] = family_load.get(note.family, 0) + ing.percent
        intensity_sum += note.intensity * ing.percent

    avg_intensity = intensity_sum / total if total else 0

    score = 100
    for fam, load in family_load.items():
        ref = FAMILY_SHARES.get(fam)
        if ref and load / 100 > ref * 2:
            warnings.append(f"Семья «{fam}» превышает рекомендуемую долю ({load:.0f}%)")
            score -= 15
    if avg_intensity > 7.5:
        warnings.append("Композиция слишком интенсивная, риск «замыленности»")
        score -= 10
    if avg_intensity < 3:
        warnings.append("Композиция слишком слабая")
        score -= 10

    score = max(0, score)
    verdict = "Сбалансированная композиция" if score >= 80 else               "Приемлемая, есть замечания" if score >= 50 else "Требует доработки"

    return ComposeResponse(
        name=payload.name,
        total_percent=round(total, 2),
        score=score,
        verdict=verdict,
        warnings=warnings,
    )
