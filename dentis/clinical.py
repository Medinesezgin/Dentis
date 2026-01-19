# dentis/clinical.py
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class ClinicalSummary:
    text: str
    bullets: List[str]
    recommendation: str


def build_clinical_summary(
    detections: List[Dict[str, Any]],
    risk: Optional[Dict[str, Any]] = None,
    quality: Optional[Dict[str, Any]] = None,
) -> ClinicalSummary:
    dets = detections or []
    n = len(dets)
    avg_conf = (sum(float(d.get("conf", 0.0)) for d in dets) / n) if n else 0.0
    high = sum(1 for d in dets if float(d.get("conf", 0.0)) >= 0.60)
    med  = sum(1 for d in dets if 0.35 <= float(d.get("conf", 0.0)) < 0.60)
    low  = sum(1 for d in dets if float(d.get("conf", 0.0)) < 0.35)

    # Risk
    risk_score = None
    risk_level = None
    if isinstance(risk, dict):
        risk_score = risk.get("score", None)
        risk_level = risk.get("level", None)

    # Quality
    q_level = None
    q_score = None
    if isinstance(quality, dict):
        q_level = quality.get("level", None)
        q_score = quality.get("score", None)

    bullets: List[str] = []
    if n == 0:
        bullets.append("Bu analiz ayarlarında belirgin çürük bulgusu tespit edilmedi.")
    else:
        bullets.append(f"Toplam {n} adet şüpheli bölge işaretlendi (yüksek güven: {high}, orta: {med}, düşük: {low}).")
        bullets.append(f"Ortalama güven skoru {avg_conf:.2f} seviyesindedir.")

    if q_level is not None:
        bullets.append(f"Görüntü kalite değerlendirmesi: {q_level} (skor: {q_score}/100).")

    if risk_level is not None:
        bullets.append(f"Genel risk değerlendirmesi: {risk_level} (risk skoru: {risk_score}/100).")

    # Klinik tonlu özet metni
    if n == 0:
        text = (
            "Yapay zekâ tabanlı analizde, seçili eşik ve parametrelerle belirgin çürük şüphesi saptanmamıştır. "
            "Bununla birlikte görüntü kalitesi ve klinik semptomlar değerlendirilerek gerektiğinde uzman görüşü alınmalıdır."
        )
        recommendation = "Rutin kontrol önerilir; şikâyet varsa diş hekimi muayenesi planlayınız."
    else:
        # yoğunluk + güvene göre öneri
        if high >= 2 or (risk_level == "Yüksek"):
            recommendation = "Kısa süre içinde diş hekimi muayenesi önerilir."
        elif high >= 1 or med >= 2 or (risk_level == "Orta"):
            recommendation = "Yakın takip ve kontrol önerilir; gerekirse klinik değerlendirme yapılmalıdır."
        else:
            recommendation = "Gözlem ve rutin kontrol önerilir."

        text = (
            "Yapay zekâ tabanlı analizde, panoramik görüntü üzerinde çürük ile uyumlu olabilecek şüpheli bölgeler işaretlenmiştir. "
            "Bu çıktı, klinik teşhis yerine geçmez; kesin değerlendirme için ağız içi muayene ve gerekli görülürse ek görüntüleme önerilir."
        )

    return ClinicalSummary(text=text, bullets=bullets, recommendation=recommendation)
