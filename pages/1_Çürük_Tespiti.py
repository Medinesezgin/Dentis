# pages/1_Çürük_Tespiti.py
import io
import hashlib
import json
import streamlit as st
from PIL import Image
import streamlit.components.v1 as components

from dentis.ui import inject_css, top_nav
from dentis.state import init_state, reset_state
from dentis.inference import load_model_cached, run_detection, to_png_bytes
from dentis.quality import assess_image_quality
from dentis.cases import save_case
from dentis.risk import compute_risk
from dentis.clinical import build_clinical_summary


st.set_page_config(page_title="Dentis | Çürük Tespiti", page_icon="🦷", layout="wide")

init_state()
inject_css()
top_nav()


# -----------------------
# Helpers
# -----------------------
def file_sig(uploaded_file) -> str:
    if uploaded_file is None:
        return ""
    data = uploaded_file.getvalue()
    return hashlib.md5(data).hexdigest()


def clear_detection_only():
    st.session_state.dentis.annotated_bytes = None
    st.session_state.dentis.detections = []
    st.session_state.dentis.analyzed = False
    st.session_state.dentis.meta = {}


def _run_id_from(sig: str, model_path: str, conf: float, iou: float, imgsz: int, max_det: int, min_box_px: int) -> str:
    payload = {
        "sig": sig,
        "model_path": model_path,
        "conf": float(conf),
        "iou": float(iou),
        "imgsz": int(imgsz),
        "max_det": int(max_det),
        "min_box_px": int(min_box_px),
    }
    return hashlib.md5(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


# -----------------------
# Session keys
# -----------------------
if "last_upload_sig" not in st.session_state:
    st.session_state["last_upload_sig"] = ""

if "pending_analysis" not in st.session_state:
    st.session_state["pending_analysis"] = False

if "analysis_params" not in st.session_state:
    st.session_state["analysis_params"] = {}

if "last_completed_run_id" not in st.session_state:
    st.session_state["last_completed_run_id"] = ""


# -----------------------
# CSS (CTA + ALIGN FIX) + (WHITE BOX REMOVAL)
# -----------------------
st.markdown(
    """
<style>
/* CTA button */
.cta-wrap div.stButton > button{
  width: 100%;
  border: 0 !important;
  border-radius: 16px !important;
  padding: 12px 14px !important;
  font-weight: 900 !important;
  color: white !important;
  background: linear-gradient(135deg, rgba(56,189,248,.95), rgba(99,102,241,.95)) !important;
  box-shadow: 0 18px 45px rgba(2,6,23,.25), 0 0 0 1px rgba(255,255,255,.08) inset !important;
  transition: transform .12s ease, filter .12s ease;
  height: 48px !important;
}
.cta-wrap div.stButton > button:hover{
  filter: brightness(1.03);
  transform: translateY(-1px);
}
.cta-wrap div.stButton > button:active{
  transform: translateY(0px);
}

/* Secondary button same height */
.secondary-wrap div.stButton > button{
  width: 100%;
  border-radius: 16px !important;
  padding: 12px 14px !important;
  font-weight: 900 !important;
  height: 48px !important;
}

/* ===== Preview alignment: remove WHITE BOXES completely ===== */
/* Outer wrapper: no card look */
.dentisImgCard{
  background: transparent !important;
  border: 0 !important;
  box-shadow: none !important;
  padding: 0 !important;
  margin: 0 !important;
  min-height: 50px;          /* hizayı korur */
  display: flex;
  flex-direction: column;
}
.dentisImgHead{
  margin: 0 0 4px 0;
  font-size: 30px;
  font-weight: 900;
  color: #0f172a;
}
.dentisImgMeta{
  color: rgba(15,23,42,.55);
  font-size: 13px;
  margin-bottom: 10px;
}

/* Frame: no background, no border, no rounded panel */
.dentisImgFrame{
  flex: 1;
  display: flex;
  align-items: flex-start;
  justify-content: flex-start;
  background: transparent !important;
  border: 0 !important;
  border-radius: 0 !important;
  overflow: visible !important;
  padding: 0 !important;
}

/* Streamlit image itself: keep nice rounding without container box */
.dentisImgFrame img{
  border-radius: 18px !important;
}

/* Optional: if Streamlit wraps image in a container, kill its bg too */
div[data-testid="stImage"]{
  background: transparent !important;
  border: 0 !important;
  box-shadow: none !important;
}
</style>
""",
    unsafe_allow_html=True,
)


# -----------------------
# HERO (TOP)
# -----------------------
def render_hero():
    pending = bool(st.session_state.get("pending_analysis", False))
    analyzed = bool(getattr(st.session_state.dentis, "analyzed", False))
    det_count = len(getattr(st.session_state.dentis, "detections", []) or [])
    q_score = "-"
    try:
        q_score = st.session_state.dentis.meta.get("quality", {}).get("score", "-")
    except Exception:
        pass

    if pending:
        live_label = "Analiz"
        dot_cls = "dotRun"
    elif analyzed:
        live_label = "Bitti"
        dot_cls = "dotDone"
    else:
        live_label = "Bekliyor"
        dot_cls = "dotWait"

    step2_cls = "active" if pending else ""
    step3_cls = "done glow" if analyzed else ""

    hero_html = f"""
<style>
.heroWrap{{
  border-radius: 28px;
  padding: 26px 26px 22px 26px;
  border: 1px solid rgba(255,255,255,.10);
  background:
    radial-gradient(1200px 420px at 20% 0%, rgba(56,189,248,.28), transparent 60%),
    radial-gradient(1200px 520px at 80% 10%, rgba(99,102,241,.28), transparent 62%),
    linear-gradient(135deg, rgba(7,17,30,.92), rgba(9,32,55,.92));
  box-shadow: 0 34px 90px rgba(2,6,23,.45);
}}
.heroGrid{{
  display:grid;
  grid-template-columns: 1.15fr .85fr;
  gap: 18px;
  align-items: stretch;
}}
.hTitle{{
  margin:0;
  font-size: 42px;
  line-height: 1.08;
  letter-spacing: -0.02em;
  color: rgba(255,255,255,.96);
  font-weight: 900;
}}
.hDesc{{
  margin: 10px 0 14px 0;
  color: rgba(226,232,240,.86);
  font-size: 15.5px;
  line-height: 1.6;
}}
.stepperX{{
  display:flex;
  gap:10px;
  flex-wrap:wrap;
  margin-top: 10px;
}}
.stepX{{
  display:flex;
  align-items:center;
  gap:10px;
  padding: 10px 12px;
  border-radius: 16px;
  background: rgba(255,255,255,.06);
  border: 1px solid rgba(255,255,255,.10);
  color: rgba(226,232,240,.90);
  font-weight: 800;
  font-size: 13px;
}}
.stepX .num{{
  width: 26px; height: 26px; border-radius: 10px;
  display:flex; align-items:center; justify-content:center;
  background: rgba(255,255,255,.10);
  border: 1px solid rgba(255,255,255,.12);
  color: rgba(255,255,255,.92);
}}
.stepX.active{{
  background: rgba(56,189,248,.14);
  border-color: rgba(56,189,248,.28);
}}
.stepX.done{{
  background: rgba(34,197,94,.14);
  border-color: rgba(34,197,94,.30);
}}
.stepX.glow{{
  box-shadow: 0 0 0 1px rgba(34,197,94,.22) inset, 0 0 22px rgba(34,197,94,.18);
}}
.heroRightX{{
  border-radius: 22px;
  padding: 16px 16px 14px 16px;
  background: rgba(255,255,255,.06);
  border: 1px solid rgba(255,255,255,.10);
  box-shadow: 0 14px 40px rgba(2,6,23,.25);
}}
.k{{
  font-size: 12px;
  letter-spacing: .12em;
  font-weight: 900;
  color: rgba(226,232,240,.72);
  margin-bottom: 6px;
}}
.v{{
  font-size: 14px;
  font-weight: 800;
  color: rgba(255,255,255,.92);
  margin-bottom: 12px;
}}
.statusRow{{
  display:flex;
  gap:10px;
  flex-wrap:wrap;
  align-items:center;
  margin-bottom: 10px;
}}
.statusBadge{{
  display:flex;
  align-items:center;
  gap:8px;
  padding: 9px 11px;
  border-radius: 14px;
  background: rgba(2,6,23,.35);
  border: 1px solid rgba(255,255,255,.10);
  color: rgba(255,255,255,.92);
  font-weight: 900;
  font-size: 13px;
}}
.dotLive{{
  width: 9px; height: 9px; border-radius: 99px;
  box-shadow: 0 0 0 4px rgba(255,255,255,.06);
}}
.dotWait{{ background: rgba(148,163,184,.95); }}
.dotRun {{
  background: rgba(56,189,248,.95);
  box-shadow: 0 0 0 4px rgba(56,189,248,.14);
  animation: pulse 1.1s infinite;
}}
.dotDone {{
  background: rgba(34,197,94,.95);
  box-shadow: 0 0 0 4px rgba(34,197,94,.14);
}}
@keyframes pulse {{
  0% {{ transform: scale(1); opacity:.95; }}
  50% {{ transform: scale(1.15); opacity:.80; }}
  100% {{ transform: scale(1); opacity:.95; }}
}}
.tagrowX{{ display:flex; gap:10px; flex-wrap:wrap; margin-top: 8px; }}
.tagX{{
  padding: 7px 10px;
  border-radius: 999px;
  font-weight: 800;
  font-size: 12.5px;
  background: rgba(255,255,255,.07);
  border: 1px solid rgba(255,255,255,.10);
  color: rgba(226,232,240,.92);
}}
.smallHint{{
  margin-top: 10px;
  color: rgba(226,232,240,.72);
  font-size: 12.5px;
}}
</style>

<div class="heroWrap">
  <div class="heroGrid">
    <div>
      <div class="hTitle">Çürük Tespiti</div>
      <div class="hDesc">
        Panoramik röntgen görüntüsünü yükleyin, ayarları seçin ve tek tıkla analizi başlatın.
        Sonuçlar ve kalite ölçümleri aşağıda otomatik güncellenir.
      </div>

      <div class="stepperX">
        <div class="stepX active"><span class="num">1</span> Görüntü Yükle</div>
        <div class="stepX {step2_cls}"><span class="num">2</span> Analiz Et</div>
        <div class="stepX {step3_cls}"><span class="num">3</span> Sonucu İncele</div>
      </div>

      <div class="smallHint">İpucu: Düşük kalite uyarısı çıkarsa “Yine de analizi çalıştır” seçeneğini açabilirsiniz.</div>
    </div>

    <div class="heroRightX">
      <div class="k">CANLI DURUM</div>
      <div class="v">Model: YOLO • Çıktı: Tespitli görsel + risk/klinik özet</div>

      <div class="statusRow">
        <div class="statusBadge"><span class="dotLive {dot_cls}"></span>{live_label}</div>
        <div class="statusBadge" title="Toplam tespit">🔎 {det_count} kutu</div>
        <div class="statusBadge" title="Kalite Skoru">🧪 {q_score}</div>
      </div>

      <div class="tagrowX">
        <div class="tagX">Kalite Skoru</div>
        <div class="tagX">Tek Tık Analiz</div>
        <div class="tagX">Vaka Kaydı</div>
      </div>
    </div>
  </div>
</div>
"""
    components.html(hero_html, height=245, scrolling=False)


render_hero()
st.write("")


# -----------------------
# TOP ROW (Input + Controls)
# -----------------------
left, right = st.columns([1.05, 1.35], gap="large")

with left:
    st.markdown('<div class="dentis-card">', unsafe_allow_html=True)
    st.markdown("### Röntgen Görüntüsü")

    uploaded = st.file_uploader("PNG/JPG/JPEG", type=["png", "jpg", "jpeg"], label_visibility="collapsed")

    cA, cB, cC = st.columns(3)
    with cA:
        st.metric("Model", "YOLO")
    with cB:
        st.metric(
            "Durum",
            "Analizli" if st.session_state.dentis.analyzed else ("Analiz" if st.session_state["pending_analysis"] else "Bekliyor")
        )
    with cC:
        st.metric("Tespit", len(st.session_state.dentis.detections or []))

    st.markdown("</div>", unsafe_allow_html=True)

with right:
    st.markdown('<div class="dentis-card">', unsafe_allow_html=True)
    st.markdown("### Tespit Ayarları (Gelişmiş)")

    with st.expander("Ayarları Aç / Kapat", expanded=False):
        default_model_path = "saved_models/best.pt"
        st.text_input("Model yolu", value=default_model_path, key="model_path")

        st.slider("Güven Eşiği (conf)", 0.05, 0.90, 0.35, 0.01, key="conf")
        st.slider("IoU Eşik Değeri (NMS)", 0.10, 0.90, 0.45, 0.01, key="iou")
        st.selectbox("Görüntü Boyutu (imgsz)", [640, 832, 960, 1024], index=3, key="imgsz")
        st.number_input("Maks. Tespit", 1, 300, 60, 1, key="max_det")
        st.slider("Minimum Kutu Boyutu (px)", 1, 80, 10, 1, key="min_box_px")

        st.caption("İpucu: Daha çok tespit için conf’u düşürün; gürültü artarsa min kutuyu 12–18 px yapın.")

    b1, b2 = st.columns(2, gap="medium")
    with b1:
        st.markdown('<div class="cta-wrap">', unsafe_allow_html=True)
        analyze_btn = st.button("⚡ Analiz Et", use_container_width=True, key="cta_analyze")
        st.markdown("</div>", unsafe_allow_html=True)
    with b2:
        st.markdown('<div class="secondary-wrap">', unsafe_allow_html=True)
        reset_btn = st.button("🧼 Sıfırla", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)


# -----------------------
# Reset
# -----------------------
if reset_btn:
    reset_state()
    st.session_state["last_upload_sig"] = ""
    st.session_state["pending_analysis"] = False
    st.session_state["analysis_params"] = {}
    st.session_state["last_completed_run_id"] = ""
    st.success("Oturum verileri sıfırlandı.")
    st.stop()


# -----------------------
# Image loading
# -----------------------
img_pil = None
image_name = ""
current_sig = ""

if uploaded is not None:
    current_sig = file_sig(uploaded)
    if current_sig != st.session_state["last_upload_sig"]:
        st.session_state["last_upload_sig"] = current_sig
        clear_detection_only()
        st.session_state["pending_analysis"] = False
        st.session_state["analysis_params"] = {}

    img_pil = Image.open(uploaded).convert("RGB")
    image_name = uploaded.name

    st.session_state.dentis.image_name = uploaded.name
    st.session_state.dentis.original_bytes = to_png_bytes(img_pil)

else:
    if getattr(st.session_state.dentis, "original_bytes", None):
        img_pil = Image.open(io.BytesIO(st.session_state.dentis.original_bytes)).convert("RGB")
        image_name = st.session_state.dentis.image_name or ""
        current_sig = st.session_state["last_upload_sig"]
    else:
        st.info("Devam etmek için bir görüntü yükleyin.")
        st.stop()


# -----------------------
# QUALITY UI
# -----------------------
q = assess_image_quality(img_pil)

if q.level == "İyi":
    badge_cls = "ok"
    bar_color = "rgba(16,185,129,0.95)"
elif q.level == "Orta":
    badge_cls = "mid"
    bar_color = "rgba(245,158,11,0.95)"
else:
    badge_cls = "bad"
    bar_color = "rgba(239,68,68,0.95)"

pct = max(0, min(100, int(q.score)))

quality_html = f"""
<style>
.q-wrap{{margin-top:10px}}
.q-card{{background: rgba(255,255,255,0.92);border: 1px solid rgba(15,23,42,0.10);
border-radius: 18px;padding: 14px 16px 12px 16px;box-shadow: 0 10px 25px rgba(2,6,23,0.05);}}
.q-head{{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:8px}}
.q-title{{font-weight:900;font-size:18px;color:#0f172a;margin:0}}
.q-badges{{display:flex;gap:8px;align-items:center}}
.q-badge{{padding:6px 10px;border-radius:999px;font-weight:800;font-size:12px;border:1px solid rgba(15,23,42,0.10);background:#fff}}
.q-badge.ok{{background: rgba(16,185,129,0.12); border-color: rgba(16,185,129,0.25); color:#065f46;}}
.q-badge.mid{{background: rgba(245,158,11,0.12); border-color: rgba(245,158,11,0.25); color:#92400e;}}
.q-badge.bad{{background: rgba(239,68,68,0.12); border-color: rgba(239,68,68,0.25); color:#991b1b;}}
.q-bar{{height:9px;border-radius:999px;background:rgba(15,23,42,0.08);overflow:hidden;margin:8px 0 10px 0}}
.q-bar > div{{height:100%;border-radius:999px}}
.q-metrics{{display:flex;gap:8px;flex-wrap:wrap;margin-top:6px}}
.q-chip{{display:flex;gap:6px;align-items:center;padding:7px 10px;border-radius:14px;
border:1px solid rgba(15,23,42,0.10);background:rgba(248,250,252,0.9);
font-weight:700;font-size:12.5px;color:#0f172a;}}
.q-chip span{{opacity:.65;font-weight:800}}
</style>

<div class="q-wrap">
  <div class="q-card">
    <div class="q-head">
      <div class="q-title">Görüntü Kalite Kontrolü</div>
      <div class="q-badges">
        <div class="q-badge {badge_cls}">Seviye: {q.level}</div>
        <div class="q-badge">Skor: {q.score}/100</div>
      </div>
    </div>
    <div class="q-bar"><div style="width:{pct}%; background:{bar_color};"></div></div>
    <div class="q-metrics">
      <div class="q-chip"><span>Çözünürlük</span> {q.metrics["width"]}×{q.metrics["height"]}</div>
      <div class="q-chip"><span>Bulanıklık</span> {q.metrics["blur_var"]}</div>
      <div class="q-chip"><span>Parlaklık</span> {q.metrics["brightness"]}</div>
      <div class="q-chip"><span>Kontrast</span> {q.metrics["contrast"]}</div>
    </div>
  </div>
</div>
"""
components.html(quality_html, height=120, scrolling=False)

with st.expander("Detaylar (Sorunlar ve Öneriler)", expanded=False):
    cL, cR = st.columns([1, 1], gap="large")
    with cL:
        st.markdown("*Tespit Edilen Durumlar*")
        if q.issues:
            for s in q.issues:
                st.write(f"- {s}")
        else:
            st.write("- Sorun tespit edilmedi.")
    with cR:
        st.markdown("*Öneriler*")
        if q.tips:
            for t in q.tips:
                st.write(f"- {t}")
        else:
            st.write("- Öneri yok. Görüntü uygun görünüyor.")

force_run = False
if not q.ok:
    st.warning("Kalite zayıf. Sonuç doğruluğu düşebilir.")
    force_run = st.checkbox("Yine de analizi çalıştır", value=False)


# -----------------------
# PREVIEW (NO WHITE BOXES)
# -----------------------
# st.write("")
p1, p2 = st.columns(2, gap="large")

with p1:
    st.markdown('<div class="dentisImgCard">', unsafe_allow_html=True)
    st.markdown('<div class="dentisImgHead">Orijinal</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="dentisImgMeta">{image_name if image_name else "—"}</div>', unsafe_allow_html=True)
    st.markdown('<div class="dentisImgFrame">', unsafe_allow_html=True)
    st.image(img_pil, use_container_width=True)
    st.markdown("</div></div>", unsafe_allow_html=True)

with p2:
    st.markdown('<div class="dentisImgCard">', unsafe_allow_html=True)
    st.markdown('<div class="dentisImgHead">Tespitli Sonuç</div>', unsafe_allow_html=True)

    det_count = len(st.session_state.dentis.detections or [])
    st.markdown(f'<div class="dentisImgMeta">Toplam tespit: {det_count}</div>', unsafe_allow_html=True)

    st.markdown('<div class="dentisImgFrame">', unsafe_allow_html=True)
    if st.session_state.dentis.analyzed and st.session_state.dentis.annotated_bytes:
        st.image(st.session_state.dentis.annotated_bytes, use_container_width=True)
    else:
        st.info("Henüz analiz yapılmadı. Sağ üstten *Analiz Et* butonuna basın.")
    st.markdown("</div></div>", unsafe_allow_html=True)


# -----------------------
# Trigger Analysis (tek tık)
# -----------------------
if analyze_btn:
    if (not q.ok) and (not force_run):
        st.error("Analiz başlatılmadı: Görüntü kalitesi zayıf. Devam etmek için 'Yine de analizi çalıştır' seçeneğini işaretleyin.")
        st.stop()

    params = {
        "model_path": st.session_state.get("model_path", "saved_models/best.pt"),
        "conf": float(st.session_state.get("conf", 0.35)),
        "iou": float(st.session_state.get("iou", 0.45)),
        "imgsz": int(st.session_state.get("imgsz", 1024)),
        "max_det": int(st.session_state.get("max_det", 60)),
        "min_box_px": int(st.session_state.get("min_box_px", 10)),
        "sig": current_sig,
        "image_name": image_name,
    }
    st.session_state["analysis_params"] = params
    st.session_state["pending_analysis"] = True
    st.rerun()


# -----------------------
# Pending => run automatically
# -----------------------
if st.session_state["pending_analysis"]:
    params = st.session_state.get("analysis_params", {}) or {}

    run_id = _run_id_from(
        sig=params.get("sig", ""),
        model_path=params.get("model_path", ""),
        conf=float(params.get("conf", 0.35)),
        iou=float(params.get("iou", 0.45)),
        imgsz=int(params.get("imgsz", 1024)),
        max_det=int(params.get("max_det", 60)),
        min_box_px=int(params.get("min_box_px", 10)),
    )

    if st.session_state["last_completed_run_id"] == run_id:
        st.session_state["pending_analysis"] = False
    else:
        try:
            model = load_model_cached(params.get("model_path", "saved_models/best.pt"))
        except Exception as e:
            st.session_state["pending_analysis"] = False
            st.error(f"Model yüklenemedi: {e}")
            st.stop()

        with st.spinner("Analiz yapılıyor..."):
            annotated_png, dets = run_detection(
                model=model,
                img_pil=img_pil,
                conf=float(params.get("conf", 0.35)),
                iou=float(params.get("iou", 0.45)),
                imgsz=int(params.get("imgsz", 1024)),
                max_det=int(params.get("max_det", 60)),
                min_box_px=int(params.get("min_box_px", 10)),
            )

        rr = compute_risk(dets, quality_score=q.score)

        quality_dict = {"score": q.score, "level": q.level, **q.metrics}
        risk_dict = {"score": rr.score, "level": rr.level, "reasons": rr.reasons}

        cs = build_clinical_summary(
            detections=dets,
            risk=risk_dict,
            quality=quality_dict,
        )

        meta = {
            "conf": float(params.get("conf", 0.35)),
            "iou": float(params.get("iou", 0.45)),
            "imgsz": int(params.get("imgsz", 1024)),
            "max_det": int(params.get("max_det", 60)),
            "min_box_px": int(params.get("min_box_px", 10)),
            "model_path": params.get("model_path", "saved_models/best.pt"),
            "quality": quality_dict,
            "risk": risk_dict,
            "clinical": {
                "text": cs.text,
                "bullets": cs.bullets,
                "recommendation": cs.recommendation,
            },
            "run_id": run_id,
        }

        st.session_state.dentis.annotated_bytes = annotated_png
        st.session_state.dentis.detections = dets
        st.session_state.dentis.analyzed = True
        st.session_state.dentis.meta = meta

        try:
            save_case(
                image_name=st.session_state.dentis.image_name or image_name,
                original_png=st.session_state.dentis.original_bytes,
                annotated_png=annotated_png,
                detections=dets,
                meta=meta,
                quality=quality_dict,
                report_pdf=None,
            )
        except Exception as e:
            st.warning(f"Vaka kaydı yapılamadı: {e}")

        st.session_state["last_completed_run_id"] = run_id
        st.session_state["pending_analysis"] = False

        st.success(f"Analiz tamamlandı. Toplam tespit: {len(dets)}")
        st.page_link("pages/2_Sonuç_Raporu.py", label="Sonuç Raporuna Git →", icon="📄")
        st.rerun()

