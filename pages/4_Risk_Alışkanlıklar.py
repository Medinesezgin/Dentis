import streamlit as st
from dentis.state import init_state
from dentis.ui import inject_css, top_nav  # top_nav varsa kullan; yoksa bu satırı kaldır

st.set_page_config(page_title="Dentis | Riskli Alışkanlıklar", page_icon="🦷", layout="wide")

init_state()
inject_css()

# Üst menü
try:
    top_nav()
except Exception:
    pass

st.markdown("## Riskli Alışkanlıklar")
st.write("Diş sağlığını tehdit eden alışkanlıklar, risk testi ve kişiye özel öneriler.")

st.warning("""
**Dikkat!**  
Aşağıdaki alışkanlıklar ağız ve diş sağlığını ciddi şekilde tehdit edebilir.  
Erken farkındalık ve önlem almak, çürük riskini azaltmanın en etkili yoludur.
""")

# -------------------------
# RİSK TESTİ (YETİŞKİN)
# -------------------------
st.markdown("### Risk Testi (Yetişkin)")

RISK_KEYS = [
    "risk_brush_freq",
    "risk_brush_duration",
    "risk_fluoride",
    "risk_floss",
    "risk_snacks",
    "risk_sugary_drinks",
    "risk_smoking",
    "risk_dentist_visit",
]

RESULT_KEYS = ["risk_score_raw", "risk_score_100", "risk_level", "risk_tips"]

def clear_risk_test():
    # radio seçimleri + sonuçları temizle
    for k in RISK_KEYS + RESULT_KEYS:
        if k in st.session_state:
            del st.session_state[k]
    st.rerun()

st.button("Testi Sıfırla", use_container_width=False, on_click=clear_risk_test)

left, right = st.columns([1.25, 1], gap="large")

# Seçim yokken boş görünsün (otomatik seçmesin)
def radio_none(label, options, key, help=None):
    current = st.session_state.get(key, None)
    index = options.index(current) if current in options else None
    return st.radio(label, options, index=index, key=key, help=help)

# Seçenekler
q1_opts = ["Günde 2+ (sabah/akşam)", "Günde 1", "Düzensiz / haftada birkaç"]
q2_opts = ["2 dakika ve üzeri", "1–2 dakika", "1 dakikadan az"]
q3_opts = ["Evet (florürlü)", "Emin değilim", "Hayır (florürsüz)"]
q4_opts = ["Her gün", "Haftada birkaç", "Neredeyse hiç"]
q5_opts = ["Nadiren", "Günde 1 kez", "Günde 2+ kez"]
q6_opts = ["Nadiren", "Haftada birkaç", "Her gün"]
q7_opts = ["Kullanmıyorum", "Ara sıra", "Her gün"]
q8_opts = ["6 ayda bir", "Yılda 1", "Düzensiz / gitmiyorum"]

with left:
    st.markdown('<div class="dentis-card">', unsafe_allow_html=True)
    st.markdown("#### Soruları yanıtlayın")

    radio_none("Günde kaç kez dişlerinizi fırçalıyorsunuz?", q1_opts, "risk_brush_freq")
    radio_none("Fırçalama süreniz ortalama ne kadar?", q2_opts, "risk_brush_duration")
    radio_none("Florürlü diş macunu kullanıyor musunuz?", q3_opts, "risk_fluoride")
    radio_none("Diş ipi / arayüz fırçası kullanma sıklığınız?", q4_opts, "risk_floss")
    radio_none("Gün içinde şekerli/nişastalı atıştırmalık tüketiminiz?", q5_opts, "risk_snacks")
    radio_none("Asitli/şekerli içecek tüketiminiz?", q6_opts, "risk_sugary_drinks")
    radio_none("Sigara/tütün kullanımı?", q7_opts, "risk_smoking")
    radio_none("Diş hekimi kontrol sıklığınız?", q8_opts, "risk_dentist_visit")

    st.markdown("</div>", unsafe_allow_html=True)

# Puanlama (0 = en iyi, 4 = en riskli)
SCORES = {
    "risk_brush_freq": {
        "Günde 2+ (sabah/akşam)": 0,
        "Günde 1": 2,
        "Düzensiz / haftada birkaç": 4,
    },
    "risk_brush_duration": {
        "2 dakika ve üzeri": 0,
        "1–2 dakika": 2,
        "1 dakikadan az": 4,
    },
    "risk_fluoride": {
        "Evet (florürlü)": 0,
        "Emin değilim": 2,
        "Hayır (florürsüz)": 4,
    },
    "risk_floss": {
        "Her gün": 0,
        "Haftada birkaç": 2,
        "Neredeyse hiç": 4,
    },
    "risk_snacks": {
        "Nadiren": 0,
        "Günde 1 kez": 2,
        "Günde 2+ kez": 4,
    },
    "risk_sugary_drinks": {
        "Nadiren": 0,
        "Haftada birkaç": 2,
        "Her gün": 4,
    },
    "risk_smoking": {
        "Kullanmıyorum": 0,
        "Ara sıra": 2,
        "Her gün": 4,
    },
    "risk_dentist_visit": {
        "6 ayda bir": 0,
        "Yılda 1": 2,
        "Düzensiz / gitmiyorum": 4,
    },
}

TIPS = {
    "risk_brush_freq": {
        "Günde 1": "Fırçalamayı **günde 2 kez** (sabah/akşam) hedefleyin. Gece fırçalama çürük riskini belirgin azaltır.",
        "Düzensiz / haftada birkaç": "Bir **rutin** kurun: gece yatmadan önce fırçalama + sabah fırçalama. Telefon hatırlatıcı kurabilirsiniz.",
    },
    "risk_brush_duration": {
        "1–2 dakika": "**2 dakika** hedefleyin. Her çeneyi 30 sn bölgelere ayırarak süreyi tamamlayın.",
        "1 dakikadan az": "Süre çok kısa. Zamanlayıcı kullanın, **2 dakika** kuralını uygulayın.",
    },
    "risk_fluoride": {
        "Emin değilim": "Macunun içeriğinde **fluoride / florür** ibaresini kontrol edin. Florür çürük riskini düşürür.",
        "Hayır (florürsüz)": "Çürük riski artabilir. Uygunsa **florürlü** macuna geçin (hekim önerisiyle).",
    },
    "risk_floss": {
        "Haftada birkaç": "Diş ipi/arayüz fırçasını **her gün** (en azından gece) hedefleyin.",
        "Neredeyse hiç": "Ara yüz temizliği eksik kalır. Küçük bir hedefle başlayın: **haftada 3 gün**, sonra her güne çıkarın.",
    },
    "risk_snacks": {
        "Günde 1 kez": "Atıştırmayı ana öğünlere yaklaştırın. Şekerli atıştırma sonrası **su içip ağzı çalkalayın**.",
        "Günde 2+ kez": "Sık atıştırma sürekli asit saldırısı demektir. Alternatif: **yoğurt/peynir/kuruyemiş** gibi daha düşük riskli seçenekler.",
    },
    "risk_sugary_drinks": {
        "Haftada birkaç": "Asitli/şekerli içecek sonrası **su iç**, mümkünse pipet kullan. Hemen fırçalama: **30 dk bekle**.",
        "Her gün": "Çok yüksek risk. Alternatif: **su, şekersiz soda, süt**. Kademeli azaltma planı yapın (ör. haftada 1 gün azalt).",
    },
    "risk_smoking": {
        "Ara sıra": "Diş eti hastalığı ve renklenme riski artar. Sıklığı azaltma hedefi belirleyin.",
        "Her gün": "Diş eti hastalığı/halitozis/lekelenme riski yüksek. Hekim kontrolünü sıklaştırın ve bırakma desteği değerlendirin.",
    },
    "risk_dentist_visit": {
        "Yılda 1": "En az **6 ayda bir** kontrol hedefleyin. Erken çürükler daha kolay yönetilir.",
        "Düzensiz / gitmiyorum": "Rutin kontrol çürüğü erken yakalar. Yakın tarihe **kontrol randevusu** planlayın.",
    },
}

MAX_RAW = 4 * len(RISK_KEYS)  # 8 soru * 4 = 32

def compute_risk():
    answers = {k: st.session_state.get(k, None) for k in RISK_KEYS}
    if any(v is None for v in answers.values()):
        return None, None, None, ["Lütfen tüm soruları yanıtlayın."]

    raw = 0
    tips = []
    for k, ans in answers.items():
        raw += SCORES[k].get(ans, 0)
        if k in TIPS and ans in TIPS[k]:
            tips.append(f"- **{ans}** → {TIPS[k][ans]}")

    score100 = int(round((raw / MAX_RAW) * 100))

    if score100 <= 20:
        level = "Düşük"
    elif score100 <= 50:
        level = "Orta"
    else:
        level = "Yüksek"

    return raw, score100, level, tips

with right:
    st.markdown('<div class="dentis-card">', unsafe_allow_html=True)
    st.markdown("#### Sonuç Paneli")

    calc = st.button("Hesapla", use_container_width=True)

    if calc:
        raw, score100, level, tips = compute_risk()
        st.session_state["risk_score_raw"] = raw
        st.session_state["risk_score_100"] = score100
        st.session_state["risk_level"] = level
        st.session_state["risk_tips"] = tips

    score100 = st.session_state.get("risk_score_100", None)
    level = st.session_state.get("risk_level", None)
    tips = st.session_state.get("risk_tips", [])

    if score100 is None:
        st.info("Henüz sonuç hesaplanmadı. **Hesapla** butonuna basın.")
    else:
        st.markdown(f"**Ağız Sağlığı Risk Puanı:** `{score100} / 100`")
        st.progress(min(100, max(0, int(score100))) / 100)

        if level == "Düşük":
            st.success("Risk Seviyesi: **Düşük**")
        elif level == "Orta":
            st.warning("Risk Seviyesi: **Orta**")
        else:
            st.error("Risk Seviyesi: **Yüksek**")

        st.markdown("##### Kişiye Özel Öneriler")
        if tips:
            st.markdown("\n".join(tips))
        else:
            st.write("Harika. Belirgin risk tetikleyicisi görünmüyor.")

        with st.expander("Puanlama nasıl hesaplanıyor?", expanded=False):
            st.write(
                f"Bu testte her soru 0–4 arası risk puanı üretir (0 en iyi, 4 en riskli). "
                f"Toplam ham puan 0–{MAX_RAW} aralığındadır. "
                f"Ardından 0–100 aralığına ölçeklenir: "
                f"**Risk Puanı = round((Ham Puan / {MAX_RAW}) × 100)**. "
                f"Puan yükseldikçe risk artar."
            )

    st.markdown("</div>", unsafe_allow_html=True)

st.markdown("### Genel Koruma Önerileri")
st.success("""
- Düzenli fırçalama + diş ipi + ağız gargarası  
- Dengeli beslenme, sık atıştırmayı azaltma  
- Düzenli diş hekimi kontrolü (6 ayda 1)  
""")

