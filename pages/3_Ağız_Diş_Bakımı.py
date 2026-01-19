# pages/3_Ağız_Diş_Bakımı.py
import streamlit as st
from dentis.state import init_state
from dentis.ui import inject_css, top_nav

st.set_page_config(page_title="Dentis | Ağız & Diş Bakımı", page_icon="🦷", layout="wide")

init_state()
inject_css()
top_nav()

st.markdown("## Ağız & Diş Bakımı")
st.write("Sağlıklı dişler için günlük bakım rutinleri, pratik öneriler ve kısa eğitim videoları.")

# ============================
# 1) AKILLI MOD SEÇİMİ
# ============================
MODS = {
    "Genel": "general",
    "Çocuklar": "kids",
    "Ortodonti (Tel)": "ortho",
    "Diş Eti Hassasiyeti": "sensitive",
    "Ağız Kokusu": "breath",
}

left, right = st.columns([1.3, 2.7], gap="large")
with left:
    st.markdown('<div class="dentis-card">', unsafe_allow_html=True)
    st.markdown("### Profil / Mod")
    ui_mod = st.selectbox("Kime göre öneriler?", list(MODS.keys()), index=0)
    mod = MODS[ui_mod]
    st.caption("Seçtiğin moda göre tüm içerik otomatik uyarlanır.")
    st.markdown("</div>", unsafe_allow_html=True)

# ============================
# 2) İÇERİK SÖZLÜĞÜ (mode göre)
# ============================
def pick_mode(d: dict, mod_key: str):
    return d.get(mod_key) or d.get("general") or {}

CONTENT = {
    "top3": {
        "general": [
            "Günde en az 2 kez (2 dakika) fırçala.",
            "Günde en az 1 kez diş ipi / ara yüz temizliği yap.",
            "Şekerli-asıtlı tüketim sonrası su ile çalkala.",
        ],
        "kids": [
            "Fırçalama 2 dakika; ebeveyn gözetimi önerilir.",
            "Florürlü macun miktarı yaşa uygun olmalı (pirinç/tane).",
            "Şekerli atıştırmalıkları sınırla; gece biberon/şekerli içecekten kaçın.",
        ],
        "ortho": [
            "Tel çevresini arayüz fırçasıyla her öğünden sonra temizle.",
            "Diş ipi geçirici / superfloss kullan.",
            "Fırçalama süresini 3 dakikaya çıkar; braket çevresine odaklan.",
        ],
        "sensitive": [
            "Yumuşak fırça kullan, bastırma.",
            "Hassasiyet macununu düzenli kullan (etkisi zamanla artar).",
            "Çok sıcak/soğuk ve asitli içecekleri azalt.",
        ],
        "breath": [
            "Dil temizliği (dil fırçası/temizleyici) ekle.",
            "Diş ipi/ara yüz temizliği yap; koku çoğu zaman aralıklardan gelir.",
            "Bol su + şekersiz sakız (tükürüğü artırır) faydalı olabilir.",
        ],
    },

    "videos": {
        "general": [
            {"title": "Doğru Fırçalama Tekniği", "cap": "Kısa videon ile adım adım gösterim", "url": "https://www.youtube.com/watch?v=2mhwjVaOkv4"},
            {"title": "Diş İpi Nasıl Kullanılır?", "cap": "Adım adım uygulama", "url": "https://www.youtube.com/watch?v=qZmXpkwQKBM"},
            {"title": "Çocuklar İçin Diş Bakımı", "cap": "Çocuklara uygun rutin ve öneriler", "url": "https://www.youtube.com/watch?v=kV7iCtsI2aQ"},
        ],
        "kids": [
            {"title": "Çocuklar İçin Diş Bakımı", "cap": "Çocuklara uygun rutin ve öneriler", "url": "https://www.youtube.com/watch?v=kV7iCtsI2aQ"},
            {"title": "Doğru Fırçalama Tekniği", "cap": "Çocuklarda temel teknik", "url": "https://www.youtube.com/watch?v=2mhwjVaOkv4"},
            {"title": "Diş İpi Nasıl Kullanılır?", "cap": "Ebeveyn desteğiyle", "url": "https://www.youtube.com/watch?v=qZmXpkwQKBM"},
        ],
        "ortho": [
            {"title": "Doğru Fırçalama Tekniği", "cap": "Tel/braket çevresine uyarlayın", "url": "https://www.youtube.com/watch?v=2mhwjVaOkv4"},
            {"title": "Diş İpi Nasıl Kullanılır?", "cap": "Geçirici / superfloss mantığı", "url": "https://www.youtube.com/watch?v=qZmXpkwQKBM"},
            {"title": "Ağız Bakım Rutini", "cap": "Düzenli rutin çok kritik", "url": "https://www.youtube.com/watch?v=2mhwjVaOkv4"},
        ],
        "sensitive": [
            {"title": "Doğru Fırçalama Tekniği", "cap": "Nazik teknik: bastırmadan", "url": "https://www.youtube.com/watch?v=2mhwjVaOkv4"},
            {"title": "Diş İpi Nasıl Kullanılır?", "cap": "Nazikçe, zorlamadan", "url": "https://www.youtube.com/watch?v=qZmXpkwQKBM"},
            {"title": "Ağız Bakım Rutini", "cap": "Hassasiyet için stabil rutin", "url": "https://www.youtube.com/watch?v=2mhwjVaOkv4"},
        ],
        "breath": [
            {"title": "Doğru Fırçalama Tekniği", "cap": "Dil temizliğini de ekle", "url": "https://www.youtube.com/watch?v=2mhwjVaOkv4"},
            {"title": "Diş İpi Nasıl Kullanılır?", "cap": "Arayüz temizliği önemli", "url": "https://www.youtube.com/watch?v=qZmXpkwQKBM"},
            {"title": "Ağız Bakım Rutini", "cap": "Koku yönetimi için rutin", "url": "https://www.youtube.com/watch?v=2mhwjVaOkv4"},
        ],
    },

    "brush": {
        "general": {
            "title": "Diş Nasıl Fırçalanmalı?",
            "bullets": [
                "Günde **en az 2 kez** (sabah–akşam) fırçalayın.",
                "Fırçalama süresi **en az 2 dakika** olmalı.",
                "Fırçayı diş eti çizgisine **45° açıyla** yerleştirin.",
                "**Dairesel ve nazik** hareketlerle tüm yüzeyleri gezdirin.",
                "Azı dişlerinin arka yüzlerini unutmayın.",
                "**Dil yüzeyini** de fırçalayın (ağız kokusunu azaltır).",
            ],
            "tips": ["Fırçayı çok bastırmak diş eti çekilmesini artırabilir."],
        },
        "kids": {
            "title": "Çocuklarda Fırçalama",
            "bullets": [
                "Günde **2 kez**; özellikle gece yatmadan önce şart.",
                "Süre **2 dakika**; ebeveyn gözetimi önerilir.",
                "Macun miktarı yaşa uygun olmalı (çok fazla kullanmayın).",
                "Fırça yumuşak olmalı; bastırmadan uygulanmalı.",
            ],
            "tips": ["Oyunlaştırma: zamanlayıcı/şarkı ile 2 dakika tamamlatın."],
        },
        "ortho": {
            "title": "Tel/Braket ile Fırçalama",
            "bullets": [
                "Her öğünden sonra hızlı temizlik yapın.",
                "Braket çevresini **arayıcı fırça** ile temizleyin.",
                "Süreyi **3 dakikaya** çıkarın.",
                "Braket alt-üst hattını ayrı ayrı tarayın.",
            ],
            "tips": ["Braket çevresinde plak birikimi daha hızlı olur."],
        },
        "sensitive": {
            "title": "Hassasiyette Fırçalama",
            "bullets": [
                "**Yumuşak** fırça kullanın, bastırmayın.",
                "Dairesel hareketlerle kısa bölgeler halinde ilerleyin.",
                "Hassasiyet macununu düzenli kullanın.",
            ],
            "tips": ["Çok sert fırça ve sert bastırma hassasiyeti artırır."],
        },
        "breath": {
            "title": "Ağız Kokusuna Karşı Fırçalama",
            "bullets": [
                "Dişleri fırçaladıktan sonra **dil temizliği** ekleyin.",
                "Azı dişlerinin arka bölgelerini atlamayın.",
                "Düzenli arayüz temizliği yapın.",
            ],
            "tips": ["Koku çoğu zaman dil yüzeyi ve diş aralıklarından kaynaklanır."],
        },
    },

    "floss": {
        "general": {
            "title": "Diş İpi Kullanımı",
            "bullets": [
                "Günde **en az 1 kez** diş ipi kullanın.",
                "40–45 cm ip alın, parmaklara sarın.",
                "Her diş aralığını **C şeklinde** sararak temizleyin.",
                "Diş eti çizgisinin altına **nazikçe** inin; zorlamayın.",
                "Her aralık için ipten **temiz bir bölüm** kullanın.",
            ],
            "tips": ["Kanama ilk günlerde olabilir; düzenli olunca azalır."],
        },
        "kids": {
            "title": "Çocuklarda Arayüz Temizliği",
            "bullets": [
                "Çocuklarda diş aralığı uygunsa ebeveyn yardımıyla yapılmalı.",
                "Zorlamayın; uygun ürün seçimi önemli.",
                "Düzenli rutin alışkanlık kazandırır.",
            ],
            "tips": ["Diş ipi yerine yaşa uygun arayüz ürünleri tercih edilebilir."],
        },
        "ortho": {
            "title": "Ortodontide Diş İpi",
            "bullets": [
                "Diş ipi geçirici / superfloss kullanın.",
                "Tel hattının altından geçirip C şeklinde temizleyin.",
                "Her diş aralığı için temiz bölüm kullanın.",
            ],
            "tips": ["Tel varken arayüz temizliği çok daha kritik."],
        },
        "sensitive": {
            "title": "Hassasiyette Diş İpi",
            "bullets": [
                "Nazikçe uygulayın; diş etine baskı yapmayın.",
                "İlk günlerde hassasiyet olabilir; zorlamayın.",
            ],
            "tips": ["Düzenli kullanım diş eti sağlığını destekler."],
        },
        "breath": {
            "title": "Ağız Kokusu için Arayüz Temizliği",
            "bullets": [
                "Günde 1 kez mutlaka arayüz temizliği yapın.",
                "Aralıklarda kalan gıda kalıntıları kokuyu artırır.",
                "Gerekirse arayüz fırçası deneyin (uygunsa).",
            ],
            "tips": ["Koku devam ederse diş taşı/diş eti kaynaklı olabilir."],
        },
    },

    "routine": {
        "general": {
            "title": "Ağız Bakım Rutini",
            "bullets": [
                "Kahvaltıdan sonra fırçalama",
                "Öğle sonrası **su ile çalkalama** / mümkünse fırçalama",
                "Gece yatmadan önce **detaylı temizlik** (fırça + diş ipi)",
                "6 ayda bir diş hekimi kontrolü",
            ],
        },
        "kids": {
            "title": "Çocuk Rutini",
            "bullets": [
                "Sabah-akşam fırçalama (ebeveyn kontrolü)",
                "Gece yatmadan önce mutlaka fırçalama",
                "Şekerli gıda sonrası su ile çalkalama",
                "Düzenli diş hekimi kontrolleri",
            ],
        },
        "ortho": {
            "title": "Ortodonti Rutini",
            "bullets": [
                "Her öğünden sonra kısa temizlik",
                "Akşam: fırça + arayüz fırçası + ip geçirici",
                "Plak birikimine yatkın bölgeleri kontrol et",
                "Düzenli ortodonti kontrol randevularını aksatma",
            ],
        },
        "sensitive": {
            "title": "Hassasiyet Rutini",
            "bullets": [
                "Nazik fırçalama (yumuşak fırça)",
                "Hassasiyet macunu ile düzenli kullanım",
                "Asitli içecekleri azaltma",
                "Düzenli kontrol",
            ],
        },
        "breath": {
            "title": "Ağız Kokusu Rutini",
            "bullets": [
                "Fırçalama + arayüz temizliği",
                "Dil temizliği",
                "Gün içinde su tüketimi",
                "Koku sürerse diş hekimi kontrolü",
            ],
        },
    },

    "nutrition": {
        "general": {
            "title": "Sağlıklı Beslenme",
            "bullets": [
                "Şekerli atıştırmalıkları **sınırlandırın**",
                "Asitli içecek tüketimini azaltın",
                "Su tüketimini artırın (günlük 8–10 bardak)",
                "Kalsiyum açısından zengin gıdalar tercih edin",
            ],
        },
        "kids": {
            "title": "Çocuklarda Beslenme",
            "bullets": [
                "Şekerli atıştırmalık sıklığını azaltın",
                "Ara öğün yerine su/süt gibi seçenekleri tercih edin",
                "Gece şekerli içecek alışkanlığından kaçının",
            ],
        },
        "ortho": {
            "title": "Ortodontide Beslenme",
            "bullets": [
                "Çok sert/yapışkan gıdaları sınırlayın (braket riski)",
                "Şekerli-asitli tüketim sonrası su ile çalkalayın",
                "Braket çevresi temizliği için ekstra dikkat",
            ],
        },
        "sensitive": {
            "title": "Hassasiyette Beslenme",
            "bullets": [
                "Çok sıcak/soğuk tetikleyicileri azaltın",
                "Asitli içecekleri sınırlandırın",
                "Düzenli su tüketimi",
            ],
        },
        "breath": {
            "title": "Ağız Kokusunda Beslenme",
            "bullets": [
                "Su tüketimini artırın",
                "Aşırı şekerli tüketimi azaltın",
                "Şekersiz sakız (tükürüğü artırabilir)",
            ],
        },
    },

    "practical": {
        "general": [
            "Fırçanızı **3 ayda bir** değiştirin.",
            "**Florürlü** macun tercih edin.",
            "6 ayda bir diş hekimi kontrolünü aksatmayın.",
            "Şekerli tüketim sonrası ağzı **su ile çalkalamak** faydalıdır.",
        ],
        "kids": [
            "Fırça başlığını küçük ve yumuşak seçin.",
            "Fırçalamayı oyunlaştırın (2 dakikalık zamanlayıcı).",
            "Şekerli tüketim sonrası su ile çalkalatın.",
            "Düzenli diş hekimi kontrolü önemlidir.",
        ],
        "ortho": [
            "Arayüz fırçasını çantada taşıyın.",
            "Braket çevresini akşam mutlaka detaylı temizleyin.",
            "Plak birikimine yatkın bölgeleri aynada kontrol edin.",
            "Kontrolleri aksatmayın.",
        ],
        "sensitive": [
            "Bastırmadan, nazik fırçalayın.",
            "Asitli içecek sonrası hemen fırçalamayın (biraz beklemek daha iyi olabilir).",
            "Hassasiyet macununu düzenli kullanın.",
            "Kontrol randevularını aksatmayın.",
        ],
        "breath": [
            "Dil temizliği rutin olsun.",
            "Arayüz temizliği aksatılmasın.",
            "Bol su tüketin.",
            "Koku sürerse profesyonel değerlendirme alın.",
        ],
    }
}

# ============================
# 3) TOP 3 ÖZET KART
# ============================
with right:
    st.markdown('<div class="dentis-card">', unsafe_allow_html=True)
    st.markdown("### Bu modda en önemli 3 kural")
    top3 = pick_mode(CONTENT["top3"], mod)
    for i, item in enumerate(top3, 1):
        st.markdown(f"**{i}.** {item}")
    st.markdown("</div>", unsafe_allow_html=True)

st.write("")

# ============================
# 4) SEKME YAPISI
# ============================
tab1, tab2, tab3 = st.tabs(["🎥 Eğitim Videoları", "🪥 Rutin & Teknikler", "🥗 Beslenme & İpuçları"])

with tab1:
    st.markdown("### Eğitim Videoları")
    vids = pick_mode(CONTENT["videos"], mod)
    cols = st.columns(3, gap="large")
    for idx, v in enumerate(vids[:3]):
        with cols[idx]:
            st.markdown('<div class="dentis-card">', unsafe_allow_html=True)
            st.markdown(f"#### {v['title']}")
            st.caption(v.get("cap", ""))
            st.video(v["url"])
            st.markdown("</div>", unsafe_allow_html=True)

with tab2:
    st.markdown("### Bakım Rehberi")

    c1, c2 = st.columns(2, gap="large")

    brush = pick_mode(CONTENT["brush"], mod)
    floss = pick_mode(CONTENT["floss"], mod)

    with c1:
        st.markdown('<div class="dentis-card">', unsafe_allow_html=True)
        st.markdown(f"### {brush.get('title','Diş Nasıl Fırçalanmalı?')}")
        for b in brush.get("bullets", []):
            st.markdown(f"- {b}")
        tips = brush.get("tips", [])
        if tips:
            st.write("")
            st.caption("İpucu")
            for t in tips:
                st.markdown(f"- {t}")
        st.markdown("</div>", unsafe_allow_html=True)

    with c2:
        st.markdown('<div class="dentis-card">', unsafe_allow_html=True)
        st.markdown(f"### {floss.get('title','Diş İpi Kullanımı')}")
        for b in floss.get("bullets", []):
            st.markdown(f"- {b}")
        tips = floss.get("tips", [])
        if tips:
            st.write("")
            st.caption("İpucu")
            for t in tips:
                st.markdown(f"- {t}")
        st.markdown("</div>", unsafe_allow_html=True)

    st.write("")
    b1, b2 = st.columns(2, gap="large")
    routine = pick_mode(CONTENT["routine"], mod)

    with b1:
        st.markdown('<div class="dentis-card">', unsafe_allow_html=True)
        st.markdown(f"### {routine.get('title','Ağız Bakım Rutini')}")
        for b in routine.get("bullets", []):
            st.markdown(f"- {b}")
        st.markdown("</div>", unsafe_allow_html=True)

    with b2:
        st.markdown('<div class="dentis-card">', unsafe_allow_html=True)
        st.markdown("### Mini Kontrol Listesi")
        st.markdown("- Bugün 2 kez fırçaladım")
        st.markdown("- Bugün arayüz temizliği yaptım")
        st.markdown("- Bugün su tüketimim iyi")
        st.caption("Not: Bu liste takip amaçlıdır; kaydedilmez.")
        st.markdown("</div>", unsafe_allow_html=True)

with tab3:
    n = pick_mode(CONTENT["nutrition"], mod)
    st.markdown('<div class="dentis-card">', unsafe_allow_html=True)
    st.markdown(f"### {n.get('title','Sağlıklı Beslenme')}")
    for b in n.get("bullets", []):
        st.markdown(f"- {b}")
    st.markdown("</div>", unsafe_allow_html=True)

    st.write("")
    tips = pick_mode(CONTENT["practical"], mod)

    st.markdown("### Pratik İpuçları")
    st.info("\n".join([f"{i+1}) {t}" for i, t in enumerate(tips)]))
