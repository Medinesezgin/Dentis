import streamlit as st
from dentis.ui import inject_css, top_nav
from dentis.state import init_state

st.set_page_config(page_title="Dentis | Hakkında", page_icon="ℹ️", layout="wide")
init_state()
inject_css()
top_nav()

st.markdown("## Hakkında")
st.write("Yapay zekâ destekli diş çürüğü tespiti sistemi — akademik çalışma ve prototip uygulama.")

st.markdown('<div class="dentis-card">', unsafe_allow_html=True)
st.markdown(
    """
### Dentis Nedir?
Dentis, panoramik diş röntgenlerinde olası çürük bölgelerini **YOLO tabanlı nesne tespiti** yaklaşımıyla işaretleyen bir prototiptir.

### Amaç
- Hızlı görsel analiz
- Eğitim amaçlı destek
- Raporlanabilir çıktı üretimi

### Önemli Not
Bu sistem bir **tanı aracı değildir**. Çıktılar klinik değerlendirme yerine geçmez.  
Kesin değerlendirme için diş hekimine başvurmanız gerekir.
    """
)
st.markdown("</div>", unsafe_allow_html=True)
