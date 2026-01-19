# streamlit_app.py
import os
import io
import json
from datetime import datetime
from typing import Tuple, List, Dict

import streamlit as st
from PIL import Image
import numpy as np
import cv2

from ultralytics import YOLO


# =========================================================
# Sabitler
# =========================================================
APP_NAME = "Dentis"
REPORT_DIR = "reports"
LAST_JSON = os.path.join(REPORT_DIR, "last_analysis.json")


# =========================================================
# Helpers
# =========================================================
def ensure_reports_dir():
    os.makedirs(REPORT_DIR, exist_ok=True)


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


def conf_bucket(conf: float) -> str:
    if conf >= 0.60:
        return "YÜKSEK"
    if conf >= 0.35:
        return "ORTA"
    return "DÜŞÜK"


def draw_boxes(
    img_bgr: np.ndarray,
    boxes_xyxy: np.ndarray,
    confs: np.ndarray,
    clss: np.ndarray,
    names: Dict[int, str],
    low_conf_threshold: float,
) -> np.ndarray:
    out = img_bgr.copy()

    for (x1, y1, x2, y2), conf, cls_id in zip(boxes_xyxy, confs, clss):
        conf = float(conf)
        cls_id = int(cls_id)
        label_name = names.get(cls_id, str(cls_id))

        # Renkler: düşük güven turuncu, diğerleri mavi
        if conf < low_conf_threshold:
            color = (0, 165, 255)  # turuncu (BGR)
        else:
            color = (255, 0, 0)    # mavi (BGR)

        # Kutu
        cv2.rectangle(out, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)

        # Etiket
        bucket = conf_bucket(conf)
        text = f"{label_name} {conf:.2f} [{bucket}]"

        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
        y_text = max(int(y1) - 10, th + 10)
        cv2.rectangle(out, (int(x1), y_text - th - 8), (int(x1) + tw + 6, y_text + 4), color, -1)
        cv2.putText(out, text, (int(x1) + 3, y_text), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

    return out


def save_last_analysis(
    model_path: str,
    conf: float,
    iou: float,
    imgsz: int,
    max_det: int,
    only_high: bool,
    high_conf_thr: float,
    min_box_px: int,
    detections: list,
    original_pil: Image.Image,
    annotated_pil: Image.Image
):
    """
    Son analizi reports/ içine kaydeder:
    - last_analysis.json
    - original_*.png
    - annotated_*.png
    """
    ensure_reports_dir()
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    orig_name = f"original_{ts}.png"
    ann_name  = f"annotated_{ts}.png"

    orig_path = os.path.join(REPORT_DIR, orig_name)
    ann_path  = os.path.join(REPORT_DIR, ann_name)

    original_pil.convert("RGB").save(orig_path)
    annotated_pil.convert("RGB").save(ann_path)

    confs_only = [d[1] for d in detections] if detections else []
    data = {
        "app": APP_NAME,
        "timestamp": ts,
        "model_path": model_path,
        "settings": {
            "conf": float(conf),
            "iou": float(iou),
            "imgsz": int(imgsz),
            "max_det": int(max_det),
            "only_high": bool(only_high),
            "high_conf_thr": float(high_conf_thr),
            "min_box_px": int(min_box_px),
        },
        "summary": {
            "total_detections": int(len(detections)),
            "max_conf": float(max(confs_only) if confs_only else 0.0),
            "min_conf": float(min(confs_only) if confs_only else 0.0),
            "avg_conf": float(sum(confs_only) / len(confs_only)) if confs_only else 0.0,
        },
        "detections": [{"label": d[0], "conf": float(d[1]), "bucket": d[2]} for d in detections],
        "files": {
            "original_image": orig_name,
            "annotated_image": ann_name
        }
    }

    with open(LAST_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def run_inference(
    model: YOLO,
    img_pil: Image.Image,
    conf: float,
    iou: float,
    imgsz: int,
    max_det: int,
    only_high: bool,
    high_conf_thr: float,
    min_box_px: int,
) -> Tuple[Image.Image, List[Tuple[str, float, str]]]:
    """
    Dönen detections:
      [(label, conf, bucket), ...]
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
    names = model.names if hasattr(model, "names") else getattr(r0, "names", {})

    detections: List[Tuple[str, float, str]] = []

    if r0.boxes is None or len(r0.boxes) == 0:
        return bgr_to_pil(img_bgr), detections

    boxes_xyxy = r0.boxes.xyxy.cpu().numpy()
    confs = r0.boxes.conf.cpu().numpy()
    clss = r0.boxes.cls.cpu().numpy()

    keep_boxes = []
    keep_confs = []
    keep_clss = []

    for (x1, y1, x2, y2), c, cid in zip(boxes_xyxy, confs, clss):
        c = float(c)
        w = float(x2 - x1)
        h = float(y2 - y1)

        # Çok küçük kutuları ele
        if w < min_box_px or h < min_box_px:
            continue

        # Only high
        if only_high and c < high_conf_thr:
            continue

        keep_boxes.append([x1, y1, x2, y2])
        keep_confs.append(c)
        keep_clss.append(int(cid))

    if len(keep_boxes) == 0:
        return bgr_to_pil(img_bgr), detections

    keep_boxes = np.array(keep_boxes, dtype=np.float32)
    keep_confs = np.array(keep_confs, dtype=np.float32)
    keep_clss = np.array(keep_clss, dtype=np.int32)

    for c, cid in zip(keep_confs, keep_clss):
        label = names.get(int(cid), str(int(cid)))
        bucket = conf_bucket(float(c))
        detections.append((label, float(c), bucket))

    # Görselde "düşük güven" rengi için referans
    low_conf_threshold = max(0.05, conf - 0.05)

    annotated_bgr = draw_boxes(
        img_bgr,
        boxes_xyxy=keep_boxes,
        confs=keep_confs,
        clss=keep_clss,
        names=names,
        low_conf_threshold=low_conf_threshold
    )

    return bgr_to_pil(annotated_bgr), detections


# =========================================================
# Streamlit UI
# =========================================================
st.set_page_config(page_title=f"{APP_NAME} • Çürük Tespiti", layout="wide")

st.title(f"{APP_NAME} — Diş Çürüğü Tespiti")
st.write("Röntgen görüntüsü yükleyin, modelin tespit ettiği çürükleri kutularla görün.")


with st.sidebar:
    st.header("Ayarlar")

    default_model_path = os.path.join("saved_models", "best.pt")
    model_path = st.text_input("Model yolu", value=default_model_path)

    st.subheader("Model Eşikleri")
    conf = st.slider("Confidence (conf)", 0.05, 0.90, 0.35, 0.01)
    iou = st.slider("IoU (NMS)", 0.10, 0.90, 0.45, 0.01)

    imgsz = st.selectbox("Görüntü boyutu (imgsz)", [640, 832, 960, 1024], index=3)
    max_det = st.number_input("Maks. tespit (max_det)", 1, 300, 50, 1)

    st.subheader("Görselleştirme Filtreleri")
    only_high = st.checkbox("Sadece yüksek güvenleri göster", value=False)
    high_conf_thr = st.slider("Yüksek güven eşiği", 0.20, 0.90, 0.50, 0.01, disabled=(not only_high))
    min_box_px = st.slider("Minimum kutu boyutu (px)", 1, 80, 10, 1)

    st.caption("İpucu: False positive azalsın istiyorsan min kutu boyutunu 12–20 px yap.")


@st.cache_resource
def cached_model(path: str) -> YOLO:
    # path değişirse cache de değişir
    return load_model(path)


uploaded = st.file_uploader("Bir röntgen görüntüsü seç (jpg/png)", type=["jpg", "jpeg", "png"])
if uploaded is None:
    st.info("Devam etmek için bir görüntü yükleyin.")
    st.stop()

img_pil = Image.open(uploaded)

try:
    model = cached_model(model_path)
except Exception as e:
    st.error(f"Model yüklenemedi: {e}")
    st.stop()

with st.spinner("Tahmin yapılıyor..."):
    annotated_pil, detections = run_inference(
        model=model,
        img_pil=img_pil,
        conf=float(conf),
        iou=float(iou),
        imgsz=int(imgsz),
        max_det=int(max_det),
        only_high=bool(only_high),
        high_conf_thr=float(high_conf_thr),
        min_box_px=int(min_box_px),
    )

# Rapor kaydı (otomatik)
try:
    save_last_analysis(
        model_path=model_path,
        conf=float(conf),
        iou=float(iou),
        imgsz=int(imgsz),
        max_det=int(max_det),
        only_high=bool(only_high),
        high_conf_thr=float(high_conf_thr),
        min_box_px=int(min_box_px),
        detections=detections,
        original_pil=img_pil,
        annotated_pil=annotated_pil
    )
except Exception as e:
    st.warning(f"Rapor kaydı oluşturulamadı: {e}")

# Görseller
col1, col2 = st.columns(2)
with col1:
    st.subheader("Orijinal")
    st.image(img_pil, width="stretch")
with col2:
    st.subheader("Tespitli Sonuç")
    st.image(annotated_pil, width="stretch")

# Sonuçlar
st.divider()
st.subheader("Tespit Özeti")

if len(detections) == 0:
    st.warning("Bu filtrelerde tespit yok. conf düşür veya 'Sadece yüksek güven' kapalı olsun.")
else:
    st.success(f"Toplam tespit: {len(detections)}")

    high_n = sum(1 for _, _, b in detections if b == "YÜKSEK")
    med_n  = sum(1 for _, _, b in detections if b == "ORTA")
    low_n  = sum(1 for _, _, b in detections if b == "DÜŞÜK")

    a, b, c = st.columns(3)
    a.metric("YÜKSEK", high_n)
    b.metric("ORTA", med_n)
    c.metric("DÜŞÜK", low_n)

    st.write("")
    st.markdown("### Tespit Listesi (conf yüksekten düşüğe)")

    detections_sorted = sorted(detections, key=lambda x: x[1], reverse=True)
    for i, (lbl, score, bucket) in enumerate(detections_sorted, 1):
        st.markdown(f"{i}. **{lbl}** — conf: **{score:.2f}**  `{bucket}`")

# İndir
png_bytes = pil_to_png_bytes(annotated_pil)
st.download_button(
    label="Tespitli görseli indir (PNG)",
    data=png_bytes,
    file_name="dentis_caries_detected.png",
    mime="image/png"
)
