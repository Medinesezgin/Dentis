# dentis/quality.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Any, List

import numpy as np
import cv2
from PIL import Image


@dataclass
class QualityResult:
    ok: bool
    level: str              # "İyi" | "Orta" | "Zayıf"
    score: int              # 0-100
    metrics: Dict[str, Any] # width, height, blur_var, brightness, contrast
    issues: List[str]       # kısa nedenler
    tips: List[str]         # kullanıcıya öneriler


def _pil_to_gray_np(img_pil: Image.Image) -> np.ndarray:
    rgb = np.array(img_pil.convert("RGB"))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    return gray


def assess_image_quality(img_pil: Image.Image) -> QualityResult:
    gray = _pil_to_gray_np(img_pil)
    h, w = gray.shape[:2]

    # Metrikler
    blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())  # yüksek -> daha net
    brightness = float(np.mean(gray))                        # 0..255
    contrast = float(np.std(gray))                           # yüksek -> daha kontrast

    issues: List[str] = []
    tips: List[str] = []
    score = 100

    # --- Kurallar / eşikler (panoramik için makul başlangıç) ---
    # 1) Çözünürlük
    if w < 900 or h < 450:
        score -= 25
        issues.append("Çözünürlük düşük (detay kaybı olabilir).")
        tips.append("Daha yüksek çözünürlüklü panoramik görüntü yükleyin (tercihen ≥ 1200px genişlik).")

    # 2) Bulanıklık
    # Bu eşikler cihaza göre değişir; ama başlangıç için iyi çalışır.
    if blur_var < 60:
        score -= 35
        issues.append("Görüntü bulanık (netlik düşük).")
        tips.append("Görüntüyü daha net çekin/taranmış halini kullanın; kamera sallantısından kaçının.")
    elif blur_var < 120:
        score -= 15
        issues.append("Görüntü netliği orta seviyede.")
        tips.append("Mümkünse daha net/az sıkıştırılmış görsel tercih edin.")

    # 3) Aşırı karanlık / parlak
    if brightness < 60:
        score -= 20
        issues.append("Görüntü çok karanlık.")
        tips.append("Aydınlatması daha iyi/kontrastı yüksek bir çıktı deneyin.")
    elif brightness > 200:
        score -= 15
        issues.append("Görüntü çok parlak (detaylar kaybolabilir).")
        tips.append("Aşırı parlak/yanmış bölgeler olmadan tekrar dışa aktarın.")

    # 4) Düşük kontrast
    if contrast < 35:
        score -= 15
        issues.append("Kontrast düşük (diş-doku ayrımı zayıf olabilir).")
        tips.append("Kontrastı daha iyi olan çıktı veya farklı format (PNG) deneyin.")

    # Skoru sınırla
    score = max(0, min(100, score))

    # Seviye
    if score >= 80:
        level = "İyi"
        ok = True
    elif score >= 55:
        level = "Orta"
        ok = True
    else:
        level = "Zayıf"
        ok = False

    metrics = {
        "width": w,
        "height": h,
        "blur_var": round(blur_var, 2),
        "brightness": round(brightness, 2),
        "contrast": round(contrast, 2),
    }

    return QualityResult(
        ok=ok,
        level=level,
        score=score,
        metrics=metrics,
        issues=issues,
        tips=tips,
    )
