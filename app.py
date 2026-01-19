import streamlit as st
from ultralytics import YOLO
from PIL import Image
import numpy as np
import tempfile
import os

st.set_page_config(page_title="Caries Detection", layout="wide")

st.title("Dental Caries Detection (YOLO)")
st.write("Görüntü yükleyin, model tespitleri çizip sonucu gösterecek.")

MODEL_PATH = os.path.join("saved_models", "best.pt")

@st.cache_resource
def load_model():
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(f"Model bulunamadı: {MODEL_PATH}")
    return YOLO(MODEL_PATH)

model = load_model()

conf = st.slider("Confidence (conf)", min_value=0.05, max_value=0.60, value=0.20, step=0.01)

uploaded = st.file_uploader("Bir dental görüntü seç (jpg/png)", type=["jpg", "jpeg", "png"])

if uploaded:
    img = Image.open(uploaded).convert("RGB")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Orijinal")
        st.image(img, use_container_width=True)

    # YOLO predict için geçici dosyaya kaydet
    with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
        img.save(tmp.name)
        tmp_path = tmp.name

    results = model.predict(source=tmp_path, conf=conf, imgsz=640, verbose=False)

    # Sonucu çizdir
    plotted = results[0].plot()  # numpy array (BGR)
    plotted_rgb = plotted[..., ::-1]  # BGR -> RGB

    with col2:
        st.subheader("Tespitli Sonuç")
        st.image(plotted_rgb, use_container_width=True)

    # Özet bilgi
    boxes = results[0].boxes
    n = 0 if boxes is None else len(boxes)
    st.info(f"Tespit sayısı: {n}")

    # temp dosyayı sil
    try:
        os.remove(tmp_path)
    except:
        pass
