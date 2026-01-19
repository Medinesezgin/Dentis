# pages/6_Vaka_Gecmisi.py
import json
import hashlib
from pathlib import Path
import streamlit as st

from dentis.cases import list_cases, zip_case, zip_all_cases
from dentis.report import build_pdf  # sendeki build_pdf adı buysa kalsın

st.set_page_config(
    page_title="Dentis | Vaka Geçmişi",
    page_icon="🗂️",
    layout="wide"
)

st.title("🗂️ Vaka Geçmişi")
st.caption("Önceki analizler otomatik olarak kaydedilir ve buradan yönetilebilir.")

cases = list_cases(limit=200)

def load_json(p: Path):
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}

def short_case_zip_name(case_dir: Path) -> str:
    """
    Windows path limitine takılmamak için indirilen ZIP adını kısa tut.
    """
    # case_dir.name baz alınarak kısa hash
    h = hashlib.sha1(case_dir.name.encode("utf-8", errors="ignore")).hexdigest()[:10]
    return f"dentis_case_{h}.zip"

def short_all_zip_name() -> str:
    return "dentis_cases.zip"

# --- ÜST: tüm vakaları zip ---
top_l, top_r = st.columns([1, 3])
with top_l:
    try:
        zip_bytes = zip_all_cases(limit=200)
        st.download_button(
            "🗜️ Tüm Vakaları ZIP İndir",
            data=zip_bytes,
            file_name=short_all_zip_name(),
            mime="application/zip",
            use_container_width=True,
            key="dl_all_zip"
        )
    except Exception as e:
        st.error(f"ZIP oluşturulamadı: {e}")

if not cases:
    st.info("Henüz kayıtlı bir vaka yok.")
    st.stop()

# -------- VAKA LİSTESİ --------
for case_dir in cases:
    meta_path = case_dir / "meta.json"
    det_path = case_dir / "detections.json"
    pdf_path = case_dir / "report.pdf"

    meta = load_json(meta_path)
    summary = meta.get("summary", {}) or {}
    created_at = meta.get("created_at", "-")
    image_name = meta.get("image_name", "-")

    total = summary.get("total", 0)
    avg_conf = summary.get("avg_conf", 0.0)
    high = summary.get("high", 0)
    med = summary.get("med", 0)
    low = summary.get("low", 0)

    with st.container(border=True):
        c1, c2, c3, c4, c5 = st.columns([2.2, 1.2, 1, 1, 1.4])

        with c1:
            st.markdown(f"**📁 {case_dir.name}**")
            st.caption(f"📅 {created_at}")
            st.caption(f"🖼️ {image_name}")

        with c2:
            st.metric("Toplam Tespit", total)
            try:
                st.metric("Ort. Güven", f"{float(avg_conf):.2f}")
            except Exception:
                st.metric("Ort. Güven", "-")

        with c3:
            st.metric("Yüksek", high)
        with c4:
            st.metric("Orta", med)
        with c5:
            st.metric("Düşük", low)

        a1, a2, a3, a4, a5 = st.columns([1, 1, 1, 1, 1])

        # 1) Önizleme
        with a1:
            with st.expander("👁️ Önizleme"):
                op = case_dir / "original.png"
                ap = case_dir / "annotated.png"
                if op.exists():
                    st.image(op.read_bytes(), caption="Orijinal", use_container_width=True)
                if ap.exists():
                    st.image(ap.read_bytes(), caption="Tespitli", use_container_width=True)

        # 2) PDF
        with a2:
            if pdf_path.exists():
                st.download_button(
                    "📄 PDF İndir",
                    data=pdf_path.read_bytes(),
                    file_name=f"{short_case_zip_name(case_dir).replace('.zip','')}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key=f"dlpdf_{case_dir.name}"
                )
            else:
                st.button("📄 PDF Yok", disabled=True, use_container_width=True, key=f"pdf_na_{case_dir.name}")

        # 3) ZIP (EN KRİTİK: file_name kısa)
        with a3:
            try:
                zbytes = zip_case(case_dir)
                st.download_button(
                    "🗜️ ZIP İndir",
                    data=zbytes,
                    file_name=short_case_zip_name(case_dir),  # <<<<<<<<<< kısa ad
                    mime="application/zip",
                    use_container_width=True,
                    key=f"dlzip_{case_dir.name}"
                )
            except Exception as e:
                st.error(f"ZIP oluşturulamadı: {e}")

        # 4) Orijinal PNG
        with a4:
            op = case_dir / "original.png"
            if op.exists():
                st.download_button(
                    "🖼️ Orijinal",
                    data=op.read_bytes(),
                    file_name="original.png",
                    mime="image/png",
                    use_container_width=True,
                    key=f"orig_{case_dir.name}"
                )

        # 5) Tespitli PNG
        with a5:
            ap = case_dir / "annotated.png"
            if ap.exists():
                st.download_button(
                    "🦷 Tespitli",
                    data=ap.read_bytes(),
                    file_name="annotated.png",
                    mime="image/png",
                    use_container_width=True,
                    key=f"ann_{case_dir.name}"
                )
