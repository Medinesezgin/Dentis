# dentis/risk.py
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Any, Optional


@dataclass
class RiskResult:
    score: int          # 0..100
    level: str          # "Düşük" | "Orta" | "Yüksek"
    reasons: List[str]  # açıklamalar (UI/PDF için)


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def compute_risk(
    detections: List[Dict[str, Any]],
    quality_score: Optional[float] = None,   # 0..100
) -> RiskResult:
    """
    Basit ama etkili bir risk skoru.
    - Tespit sayısı ve güven skorları ağırlıklı
    - Görüntü kalitesi düşükse risk artar (belirsizlik -> klinik açıdan dikkat)
    """

    dets = detections or []
    n = len(dets)
    avg_conf = (sum(float(d.get("conf", 0.0)) for d in dets) / n) if n else 0.0

    high = sum(1 for d in dets if float(d.get("conf", 0.0)) >= 0.60)
    med  = sum(1 for d in dets if 0.35 <= float(d.get("conf", 0.0)) < 0.60)

    # 1) Tespit yoğunluğu (0..40)
    # 0 tespit -> 0, 6+ tespit -> 40
    count_part = _clamp((n / 6.0) * 40.0, 0.0, 40.0)

    # 2) Güven seviyesi (0..40)
    # Ortalama güven 0.35 altı -> düşük katkı; 0.85 -> üst sınır
    conf_norm = _clamp((avg_conf - 0.20) / (0.85 - 0.20), 0.0, 1.0)
    conf_part = conf_norm * 40.0

    # 3) Kalite etkisi (0..20)
    # kalite düşükse risk + belirsizlik artar
    q = 75.0 if quality_score is None else float(quality_score)
    # 100 kalite -> 0 ek risk, 40 kalite -> +20 ek risk
    quality_part = _clamp((100.0 - q) / 60.0 * 20.0, 0.0, 20.0)

    raw = count_part + conf_part + quality_part
    score = int(round(_clamp(raw, 0.0, 100.0)))

    if score >= 70:
        level = "Yüksek"
    elif score >= 40:
        level = "Orta"
    else:
        level = "Düşük"

    reasons: List[str] = []
    reasons.append(f"Tespit sayısı: {n} (yüksek: {high}, orta: {med})")
    reasons.append(f"Ortalama güven: {avg_conf:.2f}")
    if quality_score is not None:
        reasons.append(f"Görüntü kalite skoru: {float(quality_score):.0f}/100")
    reasons.append(f"Risk seviyesi: {level}")

    return RiskResult(score=score, level=level, reasons=reasons)
