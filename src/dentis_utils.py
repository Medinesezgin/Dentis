# src/dentis_utils.py
import os
import io
import json
from datetime import datetime
from typing import Tuple, List, Dict, Any

import numpy as np
import cv2
from PIL import Image

from ultralytics import YOLO


# ----------------------------
# Model / Görüntü Dönüşümleri
# ----------------------------
def load_model(model_path: str) -> YOLO:
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model dosyası bulunamadı: {model_path}")
    return YOLO(model_path)


def pil_to_bgr(img_pil: Image.Image) -> np.ndarray:
    img_rgb = np.array(img_pil.convert("RGB"))
    return cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)


def bgr_to_pil(img_bgr: np.ndarray) -> Image.Image:
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    return Image.fromarray(img_rgb)


def pil_to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# ----------------------------
# Skor Etiketleme
# ----------------------------
def conf_bucket(conf: float) -> str:
    # Klinik benzeri basit eşikler
    if conf >= 0.60:
        return "YÜKSEK"
    if conf >= 0.35:
        return "ORTA"
    return "DÜŞÜK"


# ----------------------------
# Kutu çizimi
# ----------------------------
def draw_boxes(
    img_bgr: np.ndarray,
    boxes_xyxy: np.ndarray,
    confs: np.ndarray,
    clss: np.ndarray,
    names: dict,
) -> np.ndarray:
    out = img_bgr.copy()

    for (x1, y1, x2, y2), conf, cls_id in zip(boxes_xyxy, confs, clss):
        conf = float(conf)
        cls_id = int(cls_id)
        label_name = names.get(cls_id, str(cls_id))

        bucket = conf_bucket(conf)

        # Renkler (BGR)
        if bucket == "YÜKSEK":
            color = (0, 0, 255)       # kırmızı
            thickness = 3
        elif bucket == "ORTA":
            color = (0, 165, 255)     # turuncu
            thickness = 2
        else:
            color = (255, 0, 0)       # mavi
            thickness = 1

        cv2.rectangle(out, (int(x1), int(y1)), (int(x2), int(y2)), color, thickness)

        text = f"{label_name} {conf:.2f} ({bucket})"
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
        y_text = max(int(y1) - 8, th + 12)

        cv2.rectangle(out, (int(x1), y_text - th - 10), (int(x1) + tw + 8, y_text + 6), color, -1)
        cv2.putText(out, text, (int(x1) + 4, y_text), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

    return out


# ----------------------------
# Inference
# ----------------------------
def run_inference(
    model: YOLO,
    img_pil: Image.Image,
    conf: float,
    iou: float,
    imgsz: int,
    max_det: int
) -> Tuple[Image.Image, List[Dict[str, Any]]]:
    """
    Dönen detections listesi örneği:
    [
      {"label":"caries", "conf":0.72, "bucket":"YÜKSEK", "xyxy":[x1,y1,x2,y2]},
      ...
    ]
    """
    img_bgr = pil_to_bgr(img_pil)

    results = model.predict(
        source=img_bgr,
        conf=conf,
        iou=iou,
        imgsz=imgsz,
        max_det=max_det,
        verbose=False
    )

    r0 = results[0]
    names = getattr(model, "names", None) or getattr(r0, "names", {}) or {}

    detections: List[Dict[str, Any]] = []

    if r0.boxes is not None and len(r0.boxes) > 0:
        boxes_xyxy = r0.boxes.xyxy.cpu().numpy()
        confs = r0.boxes.conf.cpu().numpy()
        clss = r0.boxes.cls.cpu().numpy()

        for xyxy, c, cls_id in zip(boxes_xyxy, confs, clss):
            c = float(c)
            cls_id = int(cls_id)
            label_name = names.get(cls_id, str(cls_id))
            detections.append({
                "label": label_name,
                "conf": c,
                "bucket": conf_bucket(c),
                "xyxy": [float(x) for x in xyxy.tolist()]
            })

        annotated_bgr = draw_boxes(
            img_bgr,
            boxes_xyxy=boxes_xyxy,
            confs=confs,
            clss=clss,
            names=names
        )
    else:
        annotated_bgr = img_bgr

    return bgr_to_pil(annotated_bgr), detections


# ----------------------------
# Model bilgisi
# ----------------------------
def model_params_m(model: YOLO) -> float:
    n = sum(p.numel() for p in model.model.parameters())
    return round(n / 1e6, 2)


def file_size_mb(path: str) -> float:
    if not os.path.exists(path):
        return 0.0
    return round(os.path.getsize(path) / (1024 * 1024), 2)


# ----------------------------
# Geçmiş Kaydı
# ----------------------------
def ensure_reports_dir(base_dir: str = "reports") -> str:
    os.makedirs(base_dir, exist_ok=True)
    return base_dir


def history_path(base_dir: str = "reports") -> str:
    ensure_reports_dir(base_dir)
    return os.path.join(base_dir, "history.json")


def append_history(record: Dict[str, Any], base_dir: str = "reports") -> None:
    path = history_path(base_dir)
    data = []
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f) or []
        except Exception:
            data = []

    data.append(record)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def now_ts() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
