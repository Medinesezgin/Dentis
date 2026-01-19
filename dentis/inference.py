import io
from pathlib import Path
from typing import List, Dict, Any, Tuple

import numpy as np
from PIL import Image
import cv2
import streamlit as st
from ultralytics import YOLO


@st.cache_resource
def load_model_cached(model_path: str) -> YOLO:
    p = Path(model_path)
    if not p.exists():
        raise FileNotFoundError(f"Model bulunamadı: {p}")
    return YOLO(str(p))


def pil_to_bgr(img_pil: Image.Image) -> np.ndarray:
    img_rgb = np.array(img_pil.convert("RGB"))
    return cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)


def bgr_to_pil(img_bgr: np.ndarray) -> Image.Image:
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    return Image.fromarray(img_rgb)


def draw_boxes(img_bgr: np.ndarray, dets: List[Dict[str, Any]]) -> np.ndarray:
    out = img_bgr.copy()
    for d in dets:
        x1, y1, x2, y2 = d["xyxy"]
        conf = d["conf"]
        label = d["label"]

        color = (255, 0, 0) if conf >= 0.35 else (0, 165, 255)  # mavi / turuncu
        cv2.rectangle(out, (x1, y1), (x2, y2), color, 2)

        text = f"{label} {conf:.2f}"
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
        y_text = max(y1 - 10, th + 10)
        cv2.rectangle(out, (x1, y_text - th - 8), (x1 + tw + 6, y_text + 4), color, -1)
        cv2.putText(out, text, (x1 + 3, y_text), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

    return out


def to_png_bytes(img_pil: Image.Image) -> bytes:
    buf = io.BytesIO()
    img_pil.save(buf, format="PNG")
    return buf.getvalue()


def run_detection(
    model: YOLO,
    img_pil: Image.Image,
    conf: float,
    iou: float,
    imgsz: int,
    max_det: int,
    min_box_px: int,
) -> Tuple[bytes, List[Dict[str, Any]]]:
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
    names = model.names if hasattr(model, "names") else getattr(r0, "names", {})

    dets: List[Dict[str, Any]] = []
    if r0.boxes is not None and len(r0.boxes) > 0:
        boxes = r0.boxes.xyxy.cpu().numpy()
        confs = r0.boxes.conf.cpu().numpy()
        clss = r0.boxes.cls.cpu().numpy()

        for (x1, y1, x2, y2), c, cid in zip(boxes, confs, clss):
            x1, y1, x2, y2 = map(int, [x1, y1, x2, y2])
            w = x2 - x1
            h = y2 - y1
            if w < min_box_px or h < min_box_px:
                continue

            label = names.get(int(cid), str(int(cid)))
            dets.append({
                "label": label,
                "conf": float(c),
                "xyxy": [x1, y1, x2, y2],
                "cls_id": int(cid),
                "w": int(w),
                "h": int(h),
            })

    annotated_bgr = draw_boxes(img_bgr, dets) if dets else img_bgr
    annotated_pil = bgr_to_pil(annotated_bgr)
    return to_png_bytes(annotated_pil), dets
