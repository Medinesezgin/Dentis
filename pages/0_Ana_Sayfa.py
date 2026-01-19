# pages/0_Ana_Sayfa.py
import streamlit as st
import streamlit.components.v1 as components

from dentis.ui import inject_home_css


def hero_html(model_status: str, runtime_mode: str, last_run: str) -> str:
    return f"""
    <section class="dentis-hero2">
      <div class="heroGrid">

        <div class="heroLeft">
          <h1>Yapay Zekâ Destekli Diş<br/>Çürüğü Tespiti</h1>
          <p>
            Dentis, panoramik diş röntgenlerinde olası çürük bölgelerini YOLO tabanlı bir model ile tespit eder.
            Eğitim ve akademik amaçlı, raporlanabilir bir prototip uygulamadır.
          </p>

          <div class="pillRow">
            <span class="pill">YOLO Tabanlı Tespit</span>
            <span class="pill">PDF Rapor</span>
            <span class="pill">Caries Odaklı</span>
            <span class="pill">Akademik Prototip</span>
          </div>

          <div class="ctaRow">
            <a class="ctaPrimary" href="#upload">Görüntü Yükle ve Analiz Et</a>
            <a class="ctaGhost" href="#how">Nasıl Çalışır?</a>
          </div>

          <div class="microNote">
            Klinik teşhis yerine geçmez. Sonuçlar yalnızca eğitim/araştırma amaçlıdır.
          </div>
        </div>

        <div class="heroRight">
          <div class="mockCard">
            <div class="mockTitle">Örnek Görsel / Çıktı Alanı</div>
            <div class="mockBody">
              Buraya örnek panoramik görüntü veya örnek tespit görseli ekleyebilirsin.
            </div>
          </div>

          <div class="statusCard">
            <div class="statusTitle">Sistem Durumu</div>

            <div class="statusGrid">
              <div class="statusItem">
                <div class="k">Model</div>
                <div class="v">{model_status}</div>
              </div>
              <div class="statusItem">
                <div class="k">Çalışma Modu</div>
                <div class="v">{runtime_mode}</div>
              </div>
              <div class="statusItem">
                <div class="k">Son Analiz</div>
                <div class="v">{last_run}</div>
              </div>
            </div>

          </div>
        </div>

      </div>
    </section>
    """


def feature_card_html(title: str, desc: str) -> str:
    return f"""
    <div class="featureCard">
      <div class="featureTitle">{title}</div>
      <div class="featureDesc">{desc}</div>
    </div>
    """


def main() -> None:
    st.set_page_config(page_title="Dentis • Ana Sayfa", page_icon="🦷", layout="wide")

    # CSS'i mutlaka önce bas
    inject_home_css()

    # Session defaults
    st.session_state.setdefault("model_status", "Bilinmiyor")
    st.session_state.setdefault("runtime_mode", "CPU")
    st.session_state.setdefault("last_run", "—")

    # 1) HERO HTML: components ile render
    components.html(
        hero_html(
            st.session_state["model_status"],
            st.session_state["runtime_mode"],
            st.session_state["last_run"],
        ),
        height=520,  # gerekirse 560 yap
        scrolling=False,
    )

    # 2) Feature Cards: Streamlit kolon + HTML kart
    st.markdown('<div class="sectionTitle">Öne Çıkan Özellikler</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3, gap="large")
    with c1:
        st.markdown(feature_card_html("Hızlı Analiz", "Röntgen görüntünüzü yükleyip saniyeler içinde tespit alın."), unsafe_allow_html=True)
    with c2:
        st.markdown(feature_card_html("Raporlanabilir Çıktı", "Sonuçları özetleyin, görseli indirin, PDF raporu alın."), unsafe_allow_html=True)
    with c3:
        st.markdown(feature_card_html("Eğitim İçeriği", "Ağız & diş bakımı ve riskli alışkanlıklar içerikleriyle destek."), unsafe_allow_html=True)

    # 3) Nasıl Çalışır
    st.markdown('<div id="how"></div>', unsafe_allow_html=True)
    st.markdown('<div class="sectionTitle">Nasıl Çalışır?</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="steps">
      <div class="step">
        <div class="stepNo">1</div>
        <div class="stepTxt"><b>Görüntü Yükle</b><br/>Panoramik röntgeni sisteme yükle.</div>
      </div>
      <div class="step">
        <div class="stepNo">2</div>
        <div class="stepTxt"><b>Tespit</b><br/>Model olası çürük bölgelerini işaretler.</div>
      </div>
      <div class="step">
        <div class="stepNo">3</div>
        <div class="stepTxt"><b>Rapor</b><br/>Görsel ve PDF rapor çıktısını al.</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # 4) Hızlı Başlat
    st.markdown('<div id="upload"></div>', unsafe_allow_html=True)
    st.markdown('<div class="sectionTitle">Hızlı Başlat</div>', unsafe_allow_html=True)

    left, right = st.columns([1.2, 0.8], gap="large")

    with left:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("<div class='panelTitle'>Görüntünü Analiz Et</div>", unsafe_allow_html=True)
        st.markdown("<div class='panelDesc'>Çürük Tespiti sayfasına giderek görüntü yükleyip analizi başlatabilirsin.</div>", unsafe_allow_html=True)

        b1, b2 = st.columns(2)
        with b1:
            st.button("Çürük Tespiti’ne Git", use_container_width=True)
        with b2:
            st.button("Sonuç Raporu’nu Gör", use_container_width=True)

        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("<div class='panelTitle'>Uyarı</div>", unsafe_allow_html=True)
        st.markdown("""
        <div class='panelDesc'>
          Bu uygulama eğitim/akademik prototiptir. Çıktılar klinik teşhis yerine geçmez.<br/><br/>
          En doğru değerlendirme için diş hekimi görüşü alınmalıdır.
        </div>
        """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # 5) Footer
    st.markdown("""
    <div class="footer">
      <div><b>Dentis</b> • Bitirme Projesi • v0.1</div>
      <div class="footerRight">Selçuk Üniversitesi • Bilgisayar Mühendisliği</div>
    </div>
    """, unsafe_allow_html=True)


main()
