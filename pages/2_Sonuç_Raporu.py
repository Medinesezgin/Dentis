# pages/2_Sonuç_Raporu.py
import csv
import io
import json
import hashlib
from pathlib import Path

import streamlit as st

from dentis.ui import inject_css, top_nav
from dentis.state import init_state
from dentis.report import build_pdf

# ---- dentis.cases fonksiyonlarını güvenli import et ----
try:
    from dentis.cases import list_cases
except Exception as e:
    list_cases = None

try:
    from dentis.cases import zip_case, zip_all_cases
except Exception:
    zip_case = None
    zip_all_cases = None

# Bu fonksiyonlar sende olmayabilir -> varsa aktif edeceğiz
try:
    from dentis.cases import delete_case
except Exception:
    delete_case = None

try:
    from dentis.cases import delete_all_cases
except Exception:
    delete_all_cases = None

try:
    from dentis.cases import update_case_note
except Exception:
    update_case_note = None


st.set_page_config(page_title="Dentis | Sonuç Raporu", page_icon="📄", layout="wide")

init_state()
inject_css()
top_nav()

st.markdown("## Sonuç Raporu")
st.write("Detaylı analiz sonuçları, istatistikler ve indirilebilir rapor.")

d = st.session_state.dentis

if not getattr(d, "analyzed", False):
    st.warning("Henüz analiz yapılmadı. Lütfen önce **Çürük Tespiti** sayfasında görüntü yükleyip **Analiz Et**’e basın.")
    st.stop()

# -------------------------
# 1) METRİKLER
# -------------------------
dets = d.detections or []
total = len(dets)
avg_conf = (sum(x.get("conf", 0) for x in dets) / total) if total else 0.0
high = sum(1 for x in dets if x.get("conf", 0) >= 0.60)
med = sum(1 for x in dets if 0.35 <= x.get("conf", 0) < 0.60)
low = sum(1 for x in dets if x.get("conf", 0) < 0.35)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Toplam Tespit", total)
c2.metric("Ortalama Güven", f"{avg_conf*100:.0f}%")
c3.metric("Yüksek (≥0.60)", high)
c4.metric("Orta (0.35–0.59)", med)

st.write("")
st.markdown("### Tespitli Görsel")
if getattr(d, "annotated_bytes", None):
    st.image(d.annotated_bytes, use_container_width=True)
else:
    st.info("Tespitli görsel bulunamadı (annotated_bytes boş).")

st.write("")
st.markdown("### Detaylı Tespit Listesi")

if total == 0:
    st.info("Bu ayarlarda tespit yok.")
else:
    table_rows = []
    for i, x in enumerate(sorted(dets, key=lambda z: z.get("conf", 0), reverse=True), 1):
        conf = float(x.get("conf", 0))
        risk = "Yüksek" if conf >= 0.60 else ("Orta" if conf >= 0.35 else "Düşük")
        öneri = "Acil diş hekimi kontrolü" if risk == "Yüksek" else ("Takip edilmeli" if risk == "Orta" else "Gözlem önerilir")
        table_rows.append({
            "ID": i,
            "Etiket": x.get("label", "-"),
            "Güven": round(conf, 3),
            "Risk": risk,
            "Kutu (x1,y1,x2,y2)": x.get("xyxy", []),
            "Öneri": öneri,
        })
    st.dataframe(table_rows, use_container_width=True, height=380)

st.write("")
st.markdown("### İndirme")

cA, cB, cC = st.columns([1, 1, 1])

# 1) PNG indir
with cA:
    if getattr(d, "annotated_bytes", None):
        st.download_button(
            "Tespitli Görsel (PNG) İndir",
            data=d.annotated_bytes,
            file_name="dentis_tespitli.png",
            mime="image/png",
            use_container_width=True
        )

# 2) CSV indir
with cB:
    csv_buf = io.StringIO()
    w = csv.writer(csv_buf)
    w.writerow(["label", "conf", "x1", "y1", "x2", "y2"])
    for x in dets:
        xyxy = x.get("xyxy", [None, None, None, None])
        x1, y1, x2, y2 = (xyxy + [None, None, None, None])[:4]
        w.writerow([x.get("label", "-"), f"{float(x.get('conf', 0)):.4f}", x1, y1, x2, y2])

    st.download_button(
        "Tespit Listesi (CSV) İndir",
        data=csv_buf.getvalue().encode("utf-8"),
        file_name="dentis_tespitler.csv",
        mime="text/csv",
        use_container_width=True
    )

# 3) PDF indir
with cC:
    report_payload = {
        "summary": {
            "Görüntü Adı": getattr(d, "image_name", None) or "-",
            "Toplam Tespit": total,
            "Ortalama Güven": f"{avg_conf*100:.0f}%",
            "Yüksek": high,
            "Orta": med,
            "Düşük": low,
        },
        "detections": dets,
        "meta": getattr(d, "meta", {}) or {},
        "images": {
            "original_png": getattr(d, "original_bytes", None),
            "annotated_png": getattr(d, "annotated_bytes", None),
        }
    }

    try:
        pdf_bytes = build_pdf(report_payload)
        st.download_button(
            "PDF Rapor İndir",
            data=pdf_bytes,
            file_name="dentis_rapor.pdf",
            mime="application/pdf",
            use_container_width=True
        )
    except Exception as e:
        st.warning(f"PDF üretilemedi: {e}")

# -------------------------
# 2) KAYITLI VAKALAR (liste + zip)
# -------------------------
st.write("")
st.subheader("📁 Kayıtlı Vakalar")
st.caption("Vaka kayıtları `cases/` klasöründe tutulur. Buradan görüntüleyip yönetebilirsiniz.")

if list_cases is None:
    st.error("list_cases fonksiyonu bulunamadı (dentis.cases). Vaka listesi gösterilemiyor.")
    st.stop()

def _load_meta(case_dir: Path) -> dict:
    p = case_dir / "meta.json"
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}

def _short(s: str, n: int = 52) -> str:
    s = s or "-"
    return s if len(s) <= n else s[: n - 3] + "..."

def _short_zip_name(case_dir: Path) -> str:
    # Windows path limitine takılmamak için kısa dosya adı
    h = hashlib.sha1(case_dir.name.encode("utf-8", errors="ignore")).hexdigest()[:10]
    return f"dentis_case_{h}.zip"

# list_cases() uyumlu çağrı
try:
    cases = list_cases(limit=200)
except TypeError:
    cases = list_cases()[:200]

# Üst ZIP (tüm vakalar)
top_zip_l, top_zip_r = st.columns([1.6, 3.4], vertical_alignment="center")
with top_zip_l:
    if zip_all_cases is not None:
        try:
            all_zip = zip_all_cases(limit=200)
            st.download_button(
                "🗜️ Tüm Vakaları ZIP",
                data=all_zip,
                file_name="dentis_cases.zip",
                mime="application/zip",
                use_container_width=True,
                key="dl_all_zip"
            )
        except Exception:
            st.button("🗜️ Tüm Vakaları ZIP", disabled=True, use_container_width=True)
    else:
        st.button("🗜️ Tüm Vakaları ZIP", disabled=True, use_container_width=True)

# Silme onayı state
if "confirm_delete_case" not in st.session_state:
    st.session_state.confirm_delete_case = ""
if "confirm_delete_all" not in st.session_state:
    st.session_state.confirm_delete_all = False

if not cases:
    st.info("Henüz kayıtlı vaka yok.")
else:
    for case_dir in cases:
        meta = _load_meta(case_dir)
        created_at = str(meta.get("created_at", "-")).replace("T", " ")
        image_name = meta.get("image_name", "-")
        summ = meta.get("summary", {}) or {}

        patient = (meta.get("patient") or {}) if isinstance(meta, dict) else {}
        tag0 = patient.get("tag", "") or ""
        note0 = patient.get("note", "") or ""

        total_c = summ.get("total", "-")
        avg_conf_c = summ.get("avg_conf", 0.0)
        high_c = summ.get("high", 0)
        med_c = summ.get("med", 0)
        low_c = summ.get("low", 0)

        with st.container(border=True):
            top_l, top_r = st.columns([3.2, 1.2], vertical_alignment="center")

            with top_l:
                st.markdown(f"**🗂 {case_dir.name}**")
                st.caption(f"📅 {created_at}  •  🖼 {_short(image_name)}")
                if tag0:
                    st.caption(f"🏷️ Etiket: {tag0}")

            with top_r:
                st.metric("Toplam", total_c)

            m1, m2, m3, m4 = st.columns(4)
            try:
                m1.metric("Ort. Güven", f"{float(avg_conf_c):.2f}")
            except Exception:
                m1.metric("Ort. Güven", "-")
            m2.metric("Yüksek", high_c)
            m3.metric("Orta", med_c)
            m4.metric("Düşük", low_c)

            a1, a2, a3, a4, a5 = st.columns([1.25, 1.15, 1.15, 1.05, 1.05])

            # Önizleme
            with a1:
                with st.expander("👁️ Önizleme"):
                    op = case_dir / "original.png"
                    ap = case_dir / "annotated.png"
                    if op.exists():
                        st.image(op.read_bytes(), caption="Orijinal", use_container_width=True)
                    if ap.exists():
                        st.image(ap.read_bytes(), caption="Tespitli", use_container_width=True)

            # PDF (dosyadan indir)
            with a2:
                pdf_path = case_dir / "report.pdf"
                if pdf_path.exists():
                    st.download_button(
                        "📄 PDF İndir",
                        data=pdf_path.read_bytes(),
                        file_name=f"dentis_report_{case_dir.name[:8]}.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                        key=f"pdf_{case_dir.name}"
                    )
                else:
                    st.button("📄 PDF Yok", disabled=True, use_container_width=True, key=f"pdf_na_{case_dir.name}")

            # ZIP (kısa isim)
            with a3:
                if zip_case is None:
                    st.button("🗜 ZIP", disabled=True, use_container_width=True, key=f"zip_na_{case_dir.name}")
                else:
                    try:
                        zbytes = zip_case(case_dir)
                        st.download_button(
                            "🗜 ZIP İndir",
                            data=zbytes,
                            file_name=_short_zip_name(case_dir),
                            mime="application/zip",
                            use_container_width=True,
                            key=f"zip_{case_dir.name}"
                        )
                    except Exception:
                        st.button("🗜 ZIP Yok", disabled=True, use_container_width=True, key=f"zip_na2_{case_dir.name}")

            # Not / Etiket (sadece update_case_note varsa)
            with a4:
                if update_case_note is None:
                    st.button("📝 Not", disabled=True, use_container_width=True, key=f"note_disabled_{case_dir.name}")
                else:
                    pop = st.popover("📝 Not", use_container_width=True)
                    with pop:
                        tag = st.text_input("Etiket (anonim)", value=tag0, key=f"tag_{case_dir.name}")
                        note = st.text_area("Not", value=note0, height=120, key=f"note_{case_dir.name}")
                        if st.button("Kaydet", use_container_width=True, key=f"save_note_{case_dir.name}"):
                            try:
                                update_case_note(case_dir.name, note=note, tag=tag)
                                st.success("Kaydedildi.")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Kaydedilemedi: {e}")

            # Sil (sadece delete_case varsa)
            with a5:
                if delete_case is None:
                    st.button("🗑 Sil", disabled=True, use_container_width=True, key=f"del_disabled_{case_dir.name}")
                else:
                    if st.session_state.confirm_delete_case == case_dir.name:
                        c_yes, c_no = st.columns(2)
                        if c_yes.button("✅ Sil", use_container_width=True, key=f"yes_{case_dir.name}"):
                            delete_case(case_dir.name)
                            st.session_state.confirm_delete_case = ""
                            st.success("Vaka silindi.")
                            st.rerun()
                        if c_no.button("❌", use_container_width=True, key=f"no_{case_dir.name}"):
                            st.session_state.confirm_delete_case = ""
                            st.rerun()
                    else:
                        if st.button("🗑 Sil", use_container_width=True, key=f"del_{case_dir.name}"):
                            st.session_state.confirm_delete_case = case_dir.name
                            st.rerun()

# -------------------------
# 3) TÜM VAKALARI TEMİZLE (sadece delete_all_cases varsa)
# -------------------------
st.divider()
st.subheader("⚠️ Tüm Vaka Geçmişi")

if delete_all_cases is None:
    st.info("Toplu silme özelliği kapalı (delete_all_cases fonksiyonu yok).")
else:
    if st.button("🚨 TÜM VAKALARI SİL", use_container_width=True):
        st.session_state.confirm_delete_all = True

    if st.session_state.confirm_delete_all:
        st.warning("Bu işlem geri alınamaz!")
        col1, col2 = st.columns(2)

        if col1.button("❌ Vazgeç", use_container_width=True):
            st.session_state.confirm_delete_all = False
            st.rerun()

        if col2.button("✅ Evet, Sil", use_container_width=True):
            delete_all_cases()
            st.session_state.confirm_delete_all = False
            st.success("Tüm vakalar silindi.")
            st.rerun()






# # pages/2_Sonuç_Raporu.py
# import csv
# import io
# import json
# from pathlib import Path

# import streamlit as st

# from dentis.ui import inject_css, top_nav
# from dentis.state import init_state
# from dentis.report import build_pdf
# from dentis.cases import (
#     list_cases, delete_case, delete_all_cases,
#     zip_case, zip_all_cases, update_case_note
# )

# st.set_page_config(page_title="Dentis | Sonuç Raporu", page_icon="📄", layout="wide")

# init_state()
# inject_css()
# top_nav()

# st.markdown("## Sonuç Raporu")
# st.write("Detaylı analiz sonuçları, istatistikler ve indirilebilir rapor.")

# d = st.session_state.dentis

# if not d.analyzed:
#     st.warning("Henüz analiz yapılmadı. Lütfen önce **Çürük Tespiti** sayfasında görüntü yükleyip **Analiz Et**’e basın.")
#     st.stop()

# # -------------------------
# # 1) METRİKLER
# # -------------------------
# dets = d.detections or []
# total = len(dets)
# avg_conf = (sum(x["conf"] for x in dets) / total) if total else 0.0
# high = sum(1 for x in dets if x["conf"] >= 0.60)
# med = sum(1 for x in dets if 0.35 <= x["conf"] < 0.60)
# low = sum(1 for x in dets if x["conf"] < 0.35)

# c1, c2, c3, c4 = st.columns(4)
# c1.metric("Toplam Tespit", total)
# c2.metric("Ortalama Güven", f"{avg_conf*100:.0f}%")
# c3.metric("Yüksek (≥0.60)", high)
# c4.metric("Orta (0.35–0.59)", med)

# st.write("")
# st.markdown("### Tespitli Görsel")
# if d.annotated_bytes:
#     st.image(d.annotated_bytes, use_container_width=True)
# else:
#     st.info("Tespitli görsel bulunamadı (annotated_bytes boş).")

# st.write("")
# st.markdown("### Detaylı Tespit Listesi")

# if total == 0:
#     st.info("Bu ayarlarda tespit yok.")
# else:
#     table_rows = []
#     for i, x in enumerate(sorted(dets, key=lambda z: z["conf"], reverse=True), 1):
#         risk = "Yüksek" if x["conf"] >= 0.60 else ("Orta" if x["conf"] >= 0.35 else "Düşük")
#         öneri = "Acil diş hekimi kontrolü" if risk == "Yüksek" else ("Takip edilmeli" if risk == "Orta" else "Gözlem önerilir")
#         table_rows.append({
#             "ID": i,
#             "Etiket": x["label"],
#             "Güven": round(x["conf"], 3),
#             "Risk": risk,
#             "Kutu (x1,y1,x2,y2)": x["xyxy"],
#             "Öneri": öneri,
#         })
#     st.dataframe(table_rows, use_container_width=True, height=380)

# st.write("")
# st.markdown("### İndirme")

# cA, cB, cC = st.columns([1, 1, 1])

# # 1) PNG indir
# with cA:
#     if d.annotated_bytes:
#         st.download_button(
#             "Tespitli Görsel (PNG) İndir",
#             data=d.annotated_bytes,
#             file_name="dentis_tespitli.png",
#             mime="image/png",
#             use_container_width=True
#         )

# # 2) CSV indir
# with cB:
#     csv_buf = io.StringIO()
#     w = csv.writer(csv_buf)
#     w.writerow(["label", "conf", "x1", "y1", "x2", "y2"])
#     for x in dets:
#         x1, y1, x2, y2 = x["xyxy"]
#         w.writerow([x["label"], f"{x['conf']:.4f}", x1, y1, x2, y2])

#     st.download_button(
#         "Tespit Listesi (CSV) İndir",
#         data=csv_buf.getvalue().encode("utf-8"),
#         file_name="dentis_tespitler.csv",
#         mime="text/csv",
#         use_container_width=True
#     )

# # 3) PDF indir
# with cC:
#     report_payload = {
#         "summary": {
#             "Görüntü Adı": d.image_name or "-",
#             "Toplam Tespit": total,
#             "Ortalama Güven": f"{avg_conf*100:.0f}%",
#             "Yüksek": high,
#             "Orta": med,
#             "Düşük": low,
#         },
#         "detections": dets,
#         "meta": d.meta,
#         "images": {
#             "original_png": d.original_bytes if getattr(d, "original_bytes", None) else None,
#             "annotated_png": d.annotated_bytes if getattr(d, "annotated_bytes", None) else None,
#         }
#     }

#     try:
#         pdf_bytes = build_pdf(report_payload)
#         st.download_button(
#             "PDF Rapor İndir (Profesyonel)",
#             data=pdf_bytes,
#             file_name="dentis_rapor.pdf",
#             mime="application/pdf",
#             use_container_width=True
#         )
#     except ModuleNotFoundError:
#         st.info("PDF için **reportlab** gerekli. Kurmak için: `pip install reportlab`")
#     except Exception as e:
#         st.warning(f"PDF üretilemedi: {e}")

# # -------------------------
# # 2) KAYITLI VAKALAR (ZIP + NOT/ETİKET + ONAYLI SİLME)
# # -------------------------
# st.write("")
# st.subheader("📁 Kayıtlı Vakalar")
# st.caption("Vaka kayıtları `cases/` klasöründe tutulur. Buradan görüntüleyip yönetebilirsiniz.")

# def _load_meta(case_dir: Path) -> dict:
#     p = case_dir / "meta.json"
#     if not p.exists():
#         return {}
#     try:
#         return json.loads(p.read_text(encoding="utf-8"))
#     except Exception:
#         return {}

# def _short(s: str, n: int = 52) -> str:
#     s = s or "-"
#     return s if len(s) <= n else s[: n - 3] + "..."

# # list_cases() uyumlu çağrı
# try:
#     cases = list_cases(limit=200)
# except TypeError:
#     cases = list_cases()[:200]

# # Üst ZIP (tek adım: download_button)
# top_zip_l, top_zip_r = st.columns([1.6, 3.4], vertical_alignment="center")
# with top_zip_l:
#     try:
#         all_zip = zip_all_cases(limit=200)
#         st.download_button(
#             "🗜️ Tüm Vakaları ZIP",
#             data=all_zip,
#             file_name="dentis_cases.zip",
#             mime="application/zip",
#             use_container_width=True,
#             key="dl_all_zip"
#         )
#     except Exception:
#         st.button("🗜️ Tüm Vakaları ZIP", disabled=True, use_container_width=True)

# if "confirm_delete_case" not in st.session_state:
#     st.session_state.confirm_delete_case = ""

# if not cases:
#     st.info("Henüz kayıtlı vaka yok.")
# else:
#     for case_dir in cases:
#         meta = _load_meta(case_dir)
#         created_at = str(meta.get("created_at", "-")).replace("T", " ")
#         image_name = meta.get("image_name", "-")
#         summ = meta.get("summary", {}) or {}

#         patient = (meta.get("patient") or {}) if isinstance(meta, dict) else {}
#         tag0 = patient.get("tag", "") or ""
#         note0 = patient.get("note", "") or ""

#         total_c = summ.get("total", "-")
#         avg_conf_c = summ.get("avg_conf", 0.0)
#         high_c = summ.get("high", 0)
#         med_c = summ.get("med", 0)
#         low_c = summ.get("low", 0)

#         with st.container(border=True):
#             top_l, top_r = st.columns([3.2, 1.2], vertical_alignment="center")

#             with top_l:
#                 st.markdown(f"**🗂 {case_dir.name}**")
#                 st.caption(f"📅 {created_at}  •  🖼 {_short(image_name)}")
#                 if tag0:
#                     st.caption(f"🏷️ Etiket: {tag0}")

#             with top_r:
#                 st.metric("Toplam", total_c)

#             m1, m2, m3, m4 = st.columns(4)
#             try:
#                 m1.metric("Ort. Güven", f"{float(avg_conf_c):.2f}")
#             except Exception:
#                 m1.metric("Ort. Güven", "-")
#             m2.metric("Yüksek", high_c)
#             m3.metric("Orta", med_c)
#             m4.metric("Düşük", low_c)

#             a1, a2, a3, a4, a5 = st.columns([1.25, 1.15, 1.15, 1.05, 1.05])

#             # Önizleme
#             with a1:
#                 with st.expander("👁️ Önizleme"):
#                     op = case_dir / "original.png"
#                     ap = case_dir / "annotated.png"
#                     if op.exists():
#                         st.image(op.read_bytes(), caption="Orijinal", use_container_width=True)
#                     if ap.exists():
#                         st.image(ap.read_bytes(), caption="Tespitli", use_container_width=True)

#             # PDF
#             with a2:
#                 pdf_path = case_dir / "report.pdf"
#                 if pdf_path.exists():
#                     st.download_button(
#                         "📄 PDF İndir",
#                         data=pdf_path.read_bytes(),
#                         file_name=f"{case_dir.name}.pdf",
#                         mime="application/pdf",
#                         use_container_width=True,
#                         key=f"pdf_{case_dir.name}"
#                     )
#                 else:
#                     st.button("📄 PDF Yok", disabled=True, use_container_width=True, key=f"pdf_na_{case_dir.name}")

#             # ZIP (tek adım)
#             with a3:
#                 try:
#                     zbytes = zip_case(case_dir)
#                     st.download_button(
#                         "🗜 ZIP İndir",
#                         data=zbytes,
#                         file_name=f"{case_dir.name}.zip",
#                         mime="application/zip",
#                         use_container_width=True,
#                         key=f"zip_{case_dir.name}"
#                     )
#                 except Exception:
#                     st.button("🗜 ZIP Yok", disabled=True, use_container_width=True, key=f"zip_na_{case_dir.name}")

#             # Not / Etiket
#             with a4:
#                 try:
#                     pop = st.popover("📝 Not", use_container_width=True)
#                     with pop:
#                         tag = st.text_input("Etiket (anonim)", value=tag0, key=f"tag_{case_dir.name}")
#                         note = st.text_area("Not", value=note0, height=120, key=f"note_{case_dir.name}")
#                         if st.button("Kaydet", use_container_width=True, key=f"save_note_{case_dir.name}"):
#                             try:
#                                 update_case_note(case_dir.name, note=note, tag=tag)
#                                 st.success("Kaydedildi.")
#                                 st.rerun()
#                             except Exception as e:
#                                 st.error(f"Kaydedilemedi: {e}")
#                 except Exception:
#                     with st.expander("📝 Not / Etiket"):
#                         tag = st.text_input("Etiket (anonim)", value=tag0, key=f"tag2_{case_dir.name}")
#                         note = st.text_area("Not", value=note0, height=120, key=f"note2_{case_dir.name}")
#                         if st.button("Kaydet", use_container_width=True, key=f"save_note2_{case_dir.name}"):
#                             try:
#                                 update_case_note(case_dir.name, note=note, tag=tag)
#                                 st.success("Kaydedildi.")
#                                 st.rerun()
#                             except Exception as e:
#                                 st.error(f"Kaydedilemedi: {e}")

#             # Sil (onaylı)
#             with a5:
#                 if st.session_state.confirm_delete_case == case_dir.name:
#                     c_yes, c_no = st.columns(2)
#                     if c_yes.button("✅ Sil", use_container_width=True, key=f"yes_{case_dir.name}"):
#                         delete_case(case_dir.name)
#                         st.session_state.confirm_delete_case = ""
#                         st.success("Vaka silindi.")
#                         st.rerun()
#                     if c_no.button("❌", use_container_width=True, key=f"no_{case_dir.name}"):
#                         st.session_state.confirm_delete_case = ""
#                         st.rerun()
#                 else:
#                     if st.button("🗑 Sil", use_container_width=True, key=f"del_{case_dir.name}"):
#                         st.session_state.confirm_delete_case = case_dir.name
#                         st.rerun()

# # -------------------------
# # 3) TÜM VAKALARI TEMİZLE (ONAYLI)
# # -------------------------
# st.divider()
# st.subheader("⚠️ Tüm Vaka Geçmişi")

# if "confirm_delete_all" not in st.session_state:
#     st.session_state.confirm_delete_all = False

# if st.button("🚨 TÜM VAKALARI SİL", use_container_width=True):
#     st.session_state.confirm_delete_all = True

# if st.session_state.confirm_delete_all:
#     st.warning("Bu işlem geri alınamaz!")
#     col1, col2 = st.columns(2)

#     if col1.button("❌ Vazgeç", use_container_width=True):
#         st.session_state.confirm_delete_all = False
#         st.rerun()

#     if col2.button("✅ Evet, Sil", use_container_width=True):
#         delete_all_cases()
#         st.session_state.confirm_delete_all = False
#         st.success("Tüm vakalar silindi.")
#         st.rerun()











# # pages/2_Sonuç_Raporu.py
# import csv
# import io
# import json
# from pathlib import Path

# import streamlit as st

# from dentis.ui import inject_css, top_nav
# from dentis.state import init_state
# from dentis.report import build_pdf
# from dentis.cases import (
#     list_cases, delete_case, delete_all_cases,
#     zip_case, zip_all_cases, update_case_note
# )


# st.set_page_config(page_title="Dentis | Sonuç Raporu", page_icon="📄", layout="wide")

# init_state()
# inject_css()
# top_nav()

# st.markdown("## Sonuç Raporu")
# st.write("Detaylı analiz sonuçları, istatistikler ve indirilebilir rapor.")

# d = st.session_state.dentis

# if not d.analyzed:
#     st.warning("Henüz analiz yapılmadı. Lütfen önce **Çürük Tespiti** sayfasında görüntü yükleyip **Analiz Et**’e basın.")
#     st.stop()

# # -------------------------
# # 1) METRİKLER
# # -------------------------
# dets = d.detections or []
# total = len(dets)
# avg_conf = (sum(x["conf"] for x in dets) / total) if total else 0.0
# high = sum(1 for x in dets if x["conf"] >= 0.60)
# med = sum(1 for x in dets if 0.35 <= x["conf"] < 0.60)
# low = sum(1 for x in dets if x["conf"] < 0.35)

# c1, c2, c3, c4 = st.columns(4)
# c1.metric("Toplam Tespit", total)
# c2.metric("Ortalama Güven", f"{avg_conf*100:.0f}%")
# c3.metric("Yüksek (≥0.60)", high)
# c4.metric("Orta (0.35–0.59)", med)

# st.write("")
# st.markdown("### Tespitli Görsel")
# if d.annotated_bytes:
#     st.image(d.annotated_bytes, use_container_width=True)
# else:
#     st.info("Tespitli görsel bulunamadı (annotated_bytes boş).")

# st.write("")
# st.markdown("### Detaylı Tespit Listesi")

# if total == 0:
#     st.info("Bu ayarlarda tespit yok.")
# else:
#     table_rows = []
#     for i, x in enumerate(sorted(dets, key=lambda z: z["conf"], reverse=True), 1):
#         risk = "Yüksek" if x["conf"] >= 0.60 else ("Orta" if x["conf"] >= 0.35 else "Düşük")
#         öneri = "Acil diş hekimi kontrolü" if risk == "Yüksek" else ("Takip edilmeli" if risk == "Orta" else "Gözlem önerilir")
#         table_rows.append({
#             "ID": i,
#             "Etiket": x["label"],
#             "Güven": round(x["conf"], 3),
#             "Risk": risk,
#             "Kutu (x1,y1,x2,y2)": x["xyxy"],
#             "Öneri": öneri,
#         })
#     st.dataframe(table_rows, use_container_width=True, height=380)

# st.write("")
# st.markdown("### İndirme")

# cA, cB, cC = st.columns([1, 1, 1])

# # 1) PNG indir
# with cA:
#     if d.annotated_bytes:
#         st.download_button(
#             "Tespitli Görsel (PNG) İndir",
#             data=d.annotated_bytes,
#             file_name="dentis_tespitli.png",
#             mime="image/png",
#             use_container_width=True
#         )

# # 2) CSV indir
# with cB:
#     csv_buf = io.StringIO()
#     w = csv.writer(csv_buf)
#     w.writerow(["label", "conf", "x1", "y1", "x2", "y2"])
#     for x in dets:
#         x1, y1, x2, y2 = x["xyxy"]
#         w.writerow([x["label"], f"{x['conf']:.4f}", x1, y1, x2, y2])

#     st.download_button(
#         "Tespit Listesi (CSV) İndir",
#         data=csv_buf.getvalue().encode("utf-8"),
#         file_name="dentis_tespitler.csv",
#         mime="text/csv",
#         use_container_width=True
#     )

# # 3) PDF indir
# with cC:
#     report_payload = {
#         "summary": {
#             "Görüntü Adı": d.image_name or "-",
#             "Toplam Tespit": total,
#             "Ortalama Güven": f"{avg_conf*100:.0f}%",
#             "Yüksek": high,
#             "Orta": med,
#             "Düşük": low,
#         },
#         "detections": dets,
#         "meta": d.meta,
#         "images": {
#             "original_png": d.original_bytes if getattr(d, "original_bytes", None) else None,
#             "annotated_png": d.annotated_bytes if getattr(d, "annotated_bytes", None) else None,
#         }
#     }

#     try:
#         pdf_bytes = build_pdf(report_payload)
#         st.download_button(
#             "PDF Rapor İndir (Profesyonel)",
#             data=pdf_bytes,
#             file_name="dentis_rapor.pdf",
#             mime="application/pdf",
#             use_container_width=True
#         )
#     except ModuleNotFoundError:
#         st.info("PDF için **reportlab** gerekli. Kurmak için: `pip install reportlab`")
#     except Exception as e:
#         st.warning(f"PDF üretilemedi: {e}")

# # -------------------------
# # 2) KAYITLI VAKALAR (ZIP + NOT/ETİKET + ONAYLI SİLME)
# # -------------------------
# st.write("")
# st.subheader("📁 Kayıtlı Vakalar")
# st.caption("Vaka kayıtları `cases/` klasöründe tutulur. Buradan görüntüleyip yönetebilirsiniz.")

# def _load_meta(case_dir: Path) -> dict:
#     p = case_dir / "meta.json"
#     if not p.exists():
#         return {}
#     try:
#         return json.loads(p.read_text(encoding="utf-8"))
#     except Exception:
#         return {}

# def _short(s: str, n: int = 52) -> str:
#     s = s or "-"
#     return s if len(s) <= n else s[: n - 3] + "..."

# # üst buton: tüm vakaları ZIP
# top_zip_l, top_zip_r = st.columns([1.35, 3.65], vertical_alignment="center")
# with top_zip_l:
#     if st.button("🗜️ Tüm Vakaları ZIP", use_container_width=True):
#         try:
#             all_zip = zip_all_cases(limit=200)
#             st.download_button(
#                 "İndir: dentis_cases.zip",
#                 data=all_zip,
#                 file_name="dentis_cases.zip",
#                 mime="application/zip",
#                 use_container_width=True,
#                 key="dl_all_zip"
#             )
#         except Exception as e:
#             st.error(f"ZIP oluşturulamadı: {e}")

# # list_cases
# cases = list_cases(limit=200)

# if "confirm_delete_case" not in st.session_state:
#     st.session_state.confirm_delete_case = ""

# if not cases:
#     st.info("Henüz kayıtlı vaka yok.")
# else:
#     for case_dir in cases:
#         meta = _load_meta(case_dir)
#         created_at = str(meta.get("created_at", "-")).replace("T", " ")
#         image_name = meta.get("image_name", "-")
#         summ = meta.get("summary", {}) or {}

#         patient = (meta.get("patient") or {}) if isinstance(meta, dict) else {}
#         tag0 = patient.get("tag", "")
#         note0 = patient.get("note", "")

#         total_c = summ.get("total", "-")
#         avg_conf_c = summ.get("avg_conf", 0.0)
#         high_c = summ.get("high", 0)
#         med_c = summ.get("med", 0)
#         low_c = summ.get("low", 0)

#         with st.container(border=True):
#             top_l, top_r = st.columns([3.2, 1.2], vertical_alignment="center")

#             with top_l:
#                 st.markdown(f"**🗂 {case_dir.name}**")
#                 st.caption(f"📅 {created_at}  •  🖼 {_short(image_name)}")
#                 if tag0:
#                     st.caption(f"🏷️ Etiket: {tag0}")

#             with top_r:
#                 st.metric("Toplam", total_c)

#             m1, m2, m3, m4 = st.columns(4)
#             try:
#                 m1.metric("Ort. Güven", f"{float(avg_conf_c):.2f}")
#             except Exception:
#                 m1.metric("Ort. Güven", "-")
#             m2.metric("Yüksek", high_c)
#             m3.metric("Orta", med_c)
#             m4.metric("Düşük", low_c)

#             # Aksiyonlar: Önizleme / PDF / ZIP / Not / Sil
#             a1, a2, a3, a4, a5 = st.columns([1.25, 1.15, 1.05, 1.05, 1.05])

#             with a1:
#                 with st.expander("👁️ Önizleme"):
#                     op = case_dir / "original.png"
#                     ap = case_dir / "annotated.png"
#                     if op.exists():
#                         st.image(op.read_bytes(), caption="Orijinal", use_container_width=True)
#                     if ap.exists():
#                         st.image(ap.read_bytes(), caption="Tespitli", use_container_width=True)

#             with a2:
#                 pdf_path = case_dir / "report.pdf"
#                 if pdf_path.exists():
#                     st.download_button(
#                         "📄 PDF İndir",
#                         data=pdf_path.read_bytes(),
#                         file_name=f"{case_dir.name}.pdf",
#                         mime="application/pdf",
#                         use_container_width=True,
#                         key=f"pdf_{case_dir.name}"
#                     )
#                 else:
#                     st.button("📄 PDF Yok", disabled=True, use_container_width=True, key=f"pdf_na_{case_dir.name}")

#             with a3:
#                 if st.button("🗜 ZIP", use_container_width=True, key=f"zipbtn_{case_dir.name}"):
#                     try:
#                         zbytes = zip_case(case_dir)
#                         st.download_button(
#                             "ZIP İndir",
#                             data=zbytes,
#                             file_name=f"{case_dir.name}.zip",
#                             mime="application/zip",
#                             use_container_width=True,
#                             key=f"dlzip_{case_dir.name}"
#                         )
#                     except Exception as e:
#                         st.error(f"ZIP oluşturulamadı: {e}")

#             with a4:
#                 # popover bazı sürümlerde yoksa expander'a düş
#                 try:
#                     pop = st.popover("📝 Not", use_container_width=True)
#                     with pop:
#                         tag = st.text_input("Etiket (anonim)", value=tag0, key=f"tag_{case_dir.name}")
#                         note = st.text_area("Not", value=note0, height=120, key=f"note_{case_dir.name}")
#                         if st.button("Kaydet", use_container_width=True, key=f"save_note_{case_dir.name}"):
#                             try:
#                                 update_case_note(case_dir.name, note=note, tag=tag)
#                                 st.success("Kaydedildi.")
#                                 st.rerun()
#                             except Exception as e:
#                                 st.error(f"Kaydedilemedi: {e}")
#                 except Exception:
#                     with st.expander("📝 Not / Etiket"):
#                         tag = st.text_input("Etiket (anonim)", value=tag0, key=f"tag2_{case_dir.name}")
#                         note = st.text_area("Not", value=note0, height=120, key=f"note2_{case_dir.name}")
#                         if st.button("Kaydet", use_container_width=True, key=f"save_note2_{case_dir.name}"):
#                             try:
#                                 update_case_note(case_dir.name, note=note, tag=tag)
#                                 st.success("Kaydedildi.")
#                                 st.rerun()
#                             except Exception as e:
#                                 st.error(f"Kaydedilemedi: {e}")

#             with a5:
#                 if st.session_state.confirm_delete_case == case_dir.name:
#                     c_yes, c_no = st.columns(2)
#                     if c_yes.button("✅ Sil", use_container_width=True, key=f"yes_{case_dir.name}"):
#                         delete_case(case_dir.name)
#                         st.session_state.confirm_delete_case = ""
#                         st.success("Vaka silindi.")
#                         st.rerun()
#                     if c_no.button("❌", use_container_width=True, key=f"no_{case_dir.name}"):
#                         st.session_state.confirm_delete_case = ""
#                         st.rerun()
#                 else:
#                     if st.button("🗑 Sil", use_container_width=True, key=f"del_{case_dir.name}"):
#                         st.session_state.confirm_delete_case = case_dir.name
#                         st.rerun()

# # -------------------------
# # 3) TÜM VAKALARI TEMİZLE (ONAYLI)
# # -------------------------
# st.divider()
# st.subheader("⚠️ Tüm Vaka Geçmişi")

# if "confirm_delete_all" not in st.session_state:
#     st.session_state.confirm_delete_all = False

# if st.button("🚨 TÜM VAKALARI SİL", use_container_width=True):
#     st.session_state.confirm_delete_all = True

# if st.session_state.confirm_delete_all:
#     st.warning("Bu işlem geri alınamaz!")
#     col1, col2 = st.columns(2)

#     if col1.button("❌ Vazgeç", use_container_width=True):
#         st.session_state.confirm_delete_all = False
#         st.rerun()

#     if col2.button("✅ Evet, Sil", use_container_width=True):
#         delete_all_cases()
#         st.session_state.confirm_delete_all = False
#         st.success("Tüm vakalar silindi.")
#         st.rerun()
