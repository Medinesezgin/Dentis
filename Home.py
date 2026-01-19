import streamlit as st
from dentis.ui import inject_css, top_nav
from dentis.state import init_state

st.set_page_config(page_title="Dentis | Ana Sayfa", page_icon="🦷", layout="wide")

init_state()
inject_css()
top_nav()

st.markdown(
    """
    <div class="dentis-hero">
      <h1>Yapay Zekâ Destekli Diş<br/>Çürüğü Tespiti</h1>
      <p>
        Dentis, panoramik diş röntgenlerinde olası çürük bölgelerini YOLO tabanlı bir model ile tespit eder.
        Akademik ve eğitim amaçlı, raporlanabilir bir prototip uygulamadır.
      </p>
    </div>
    """,
    unsafe_allow_html=True
)

st.write("")
c1, c2, c3 = st.columns(3)

with c1:
    st.markdown('<div class="dentis-card"><h3>Hızlı Analiz</h3><p>Röntgen görüntünüzü yükleyip saniyeler içinde tespit alın.</p></div>', unsafe_allow_html=True)
with c2:
    st.markdown('<div class="dentis-card"><h3>Raporlanabilir Çıktı</h3><p>Sonuçları tablolaştırın, görseli indirin, PDF raporu alın.</p></div>', unsafe_allow_html=True)
with c3:
    st.markdown('<div class="dentis-card"><h3>Eğitim İçeriği</h3><p>Ağız & diş bakımı ve riskli alışkanlıklar içerikleriyle destek.</p></div>', unsafe_allow_html=True)

st.write("")
st.page_link("pages/1_Çürük_Tespiti.py", label="Görüntü Yükle ve Analiz Et →", icon="🦷")
