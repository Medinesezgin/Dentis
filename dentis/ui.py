import streamlit as st


def inject_css() -> None:
    st.markdown(
        """
        <style>
        /* --- Hide Streamlit default UI parts --- */
        [data-testid="stSidebar"] { display: none !important; }
        [data-testid="stSidebarNav"] { display: none !important; }
        #MainMenu { visibility: hidden; }
        header { visibility: hidden; }
        footer { visibility: hidden; }

        /* --- Page spacing --- */
        .block-container { padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1200px; }

        /* --- Top nav container --- */
        .dentis-topbar {
            position: sticky;
            top: 0;
            z-index: 999;
            background: rgba(248, 250, 252, 0.92);
            backdrop-filter: blur(10px);
            border-bottom: 1px solid rgba(15, 23, 42, 0.08);
            padding: 10px 0;
            margin-bottom: 18px;
        }
        .dentis-logo {
            display: flex; align-items: center; gap: 10px;
            font-weight: 800; font-size: 22px; color: #0f172a;
        }
        .dentis-badge {
            width: 40px; height: 40px; border-radius: 12px;
            display: grid; place-items: center;
            background: linear-gradient(135deg, #0ea5a4 0%, #155e75 100%);
            color: white; font-weight: 900;
        }

        /* --- Buttons --- */
        .stButton button, .stDownloadButton button {
            border-radius: 12px !important;
            padding: 0.65rem 1rem !important;
            font-weight: 700 !important;
        }

        /* --- Cards --- */
        .dentis-card {
            background: white;
            border: 1px solid rgba(15, 23, 42, 0.08);
            border-radius: 18px;
            padding: 18px;
            box-shadow: 0 10px 25px rgba(2, 6, 23, 0.06);
        }
        .dentis-hero {
            border-radius: 24px;
            padding: 40px 34px;
            background: radial-gradient(1200px 420px at 20% 20%, #0ea5a440 0%, rgba(255,255,255,0) 60%),
                        linear-gradient(135deg, #0b1220 0%, #0f2743 45%, #0b1220 100%);
            color: white;
            border: 1px solid rgba(255,255,255,0.12);
            box-shadow: 0 18px 50px rgba(2, 6, 23, 0.35);
        }
        .dentis-hero h1 { font-size: 56px; line-height: 1.05; margin: 0 0 12px 0; }
        .dentis-hero p { font-size: 18px; opacity: 0.92; margin: 0 0 18px 0; }

        /* Make page links look like a navbar */
        .dentis-nav a {
            text-decoration: none !important;
            font-weight: 700 !important;
        }
        /* =================== ALIGN FIX (Images + Buttons) =================== */
.dentis-imgGrid{
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 22px;
  align-items: start;
}

.dentis-imgBox{
  border: 1px solid rgba(15,23,42,.10);
  background: rgba(255,255,255,.70);
  border-radius: 18px;
  padding: 14px;
  box-shadow: 0 18px 45px rgba(15,23,42,.06);
  min-height: 560px;         /* << ikisini aynı hizaya kilitler */
  display: flex;
  flex-direction: column;
}

.dentis-imgBox h3{
  margin: 0 0 10px 0;
  font-size: 22px;
}

.dentis-imgMeta{
  color: rgba(15,23,42,.55);
  font-size: 13px;
  margin-bottom: 10px;
}

.dentis-imgFrame{
  flex: 1;
  display: flex;
  align-items: center;       /* dikey ortala */
  justify-content: center;   /* yatay ortala */
  overflow: hidden;
  border-radius: 14px;
  background: rgba(15,23,42,.03);
}

.dentis-imgFrame img{
  width: 100%;
  height: auto;
  display: block;
}

/* Butonların aynı hizada durması için */
.dentis-btnRow{
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  align-items: stretch;
}

        
        
        /* ===== Quality UI ===== */
.q-wrap{
  margin-top: 6px;
}

.q-card{
  background: rgba(255,255,255,0.92);
  border: 1px solid rgba(15,23,42,0.10);
  border-radius: 18px;
  padding: 16px 16px 14px 16px;
  box-shadow: 0 10px 25px rgba(2,6,23,0.05);
}

.q-head{
  display:flex;
  align-items:center;
  justify-content:space-between;
  gap:12px;
  margin-bottom:10px;
}

.q-title{
  font-weight: 900;
  font-size: 18px;
  color:#0f172a;
  margin:0;
}

.q-badges{
  display:flex;
  gap:8px;
  align-items:center;
}

.q-badge{
  padding: 6px 10px;
  border-radius: 999px;
  font-weight: 800;
  font-size: 12px;
  border: 1px solid rgba(15,23,42,0.10);
  background: #ffffff;
}

.q-badge.ok{ background: rgba(16,185,129,0.12); border-color: rgba(16,185,129,0.25); color:#065f46; }
.q-badge.mid{ background: rgba(245,158,11,0.12); border-color: rgba(245,158,11,0.25); color:#92400e; }
.q-badge.bad{ background: rgba(239,68,68,0.12); border-color: rgba(239,68,68,0.25); color:#991b1b; }

.q-bar{
  height: 10px;
  border-radius: 999px;
  background: rgba(15,23,42,0.08);
  overflow:hidden;
  margin: 10px 0 10px 0;
}
.q-bar > div{
  height: 100%;
  border-radius: 999px;
}

.q-row{
  display:flex;
  justify-content: space-between;
  gap:12px;
  align-items:center;
  margin-top: 8px;
  flex-wrap: wrap;
}

.q-metrics{
  display:flex;
  gap:8px;
  flex-wrap: wrap;
  margin-top: 8px;
}

.q-chip{
  display:flex;
  gap:6px;
  align-items:center;
  padding: 8px 10px;
  border-radius: 14px;
  border: 1px solid rgba(15,23,42,0.10);
  background: rgba(248,250,252,0.9);
  font-weight: 700;
  font-size: 12.5px;
  color:#0f172a;
}
.q-chip span{
  opacity: .65;
  font-weight: 800;
}

.q-list{
  margin: 10px 0 0 0;
  padding-left: 18px;
  color:#0f172a;
  opacity: .9;
  font-size: 13.5px;
  line-height: 1.55;
}

.q-subtitle{
  font-weight: 900;
  font-size: 13px;
  margin: 10px 0 6px 0;
  opacity: .85;
}



/* ===== Dentis Layout System ===== */
.dentis-sectionTitle{
  font-size: 18px;
  font-weight: 900;
  letter-spacing: -.01em;
  margin: 0 0 10px 0;
}

.dentis-muted{ opacity:.75; }

.dentis-gridTop{
  display:grid;
  grid-template-columns: 1.05fr 1.35fr;
  gap: 18px;
}

.dentis-stepRow{
  display:flex;
  gap:10px;
  flex-wrap: wrap;
  margin: 6px 0 14px 0;
}

.dentis-step{
  display:flex;
  gap:10px;
  align-items:center;
  padding: 10px 12px;
  border-radius: 14px;
  border: 1px solid rgba(255,255,255,.14);
  background: rgba(255,255,255,.06);
  box-shadow: 0 10px 25px rgba(0,0,0,.12);
}

.dentis-step .dot{
  width: 10px; height:10px;
  border-radius: 999px;
  background: rgba(255,255,255,.30);
}
.dentis-step.active{
  border-color: rgba(20,184,166,.35);
  background: rgba(20,184,166,.12);
}
.dentis-step.active .dot{
  background: rgba(20,184,166,.95);
}

.dentis-kpiRow{
  display:flex;
  gap:10px;
  flex-wrap: wrap;
  margin-top: 10px;
}
.dentis-kpi{
  flex: 1 1 120px;
  padding: 10px 12px;
  border-radius: 14px;
  border: 1px solid rgba(15,23,42,0.08);
  background: rgba(248,250,252,0.85);
}
.dentis-kpi .k{ font-size:12px; font-weight:900; opacity:.65; }
.dentis-kpi .v{ font-size:22px; font-weight:950; margin-top:2px; }

.dentis-actions{
  display:flex;
  gap:10px;
  margin-top: 10px;
}
.dentis-actions > div{ flex: 1; }

.dentis-previewCard{
  border-radius: 18px;
  overflow: hidden;
  border: 1px solid rgba(15,23,42,0.10);
  background: rgba(255,255,255,0.92);
  box-shadow: 0 10px 25px rgba(2,6,23,0.05);
}

.dentis-imgTitle{
  display:flex;
  align-items:center;
  justify-content:space-between;
  padding: 12px 14px;
  border-bottom: 1px solid rgba(15,23,42,0.08);
}
.dentis-imgTitle h3{
  margin:0;
  font-size:16px;
  font-weight:950;
}
.dentis-imgTitle span{
  font-size:12px;
  opacity:.7;
  font-weight:800;
}

        </style>
        """,
        unsafe_allow_html=True,
    )


def top_nav() -> None:
    # Üst menü: her sayfada aynı kalsın
    st.markdown('<div class="dentis-topbar">', unsafe_allow_html=True)

    c0, c1, c2, c3, c4, c5, c6 = st.columns([2.2, 1, 1, 1.2, 1.4, 1.4, 1.2], vertical_alignment="center")

    with c0:
        st.markdown(
            """
            <div class="dentis-logo">
              <div class="dentis-badge">∿</div>
              Dentis
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Streamlit page_link ile güvenli navigasyon
    with c1:
        st.page_link("Home.py", label="Ana Sayfa")
    with c2:
        st.page_link("pages/1_Çürük_Tespiti.py", label="Çürük Tespiti")
    with c3:
        st.page_link("pages/2_Sonuç_Raporu.py", label="Sonuç Raporu")
    with c4:
        st.page_link("pages/3_Ağız_Diş_Bakımı.py", label="Ağız & Diş Bakımı")
    with c5:
        st.page_link("pages/4_Risk_Alışkanlıklar.py", label="Riskli Alışkanlıklar")
    with c6:
        st.page_link("pages/5_Hakkında.py", label="Hakkında")

    st.markdown("</div>", unsafe_allow_html=True)
