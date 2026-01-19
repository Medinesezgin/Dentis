# dentis/report.py
import io
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional


def build_pdf(report: Dict[str, Any]) -> bytes:
    """
    Profesyonel PDF raporu üretir (reportlab gerekli).
    Türkçe karakter desteği için mümkünse DejaVuSans; yoksa Windows fontlarına düşer.
    """

    # -------------------------
    # reportlab imports
    # -------------------------
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        PageBreak, Image as RLImage
    )
    from reportlab.lib.utils import ImageReader

    # ✅ FONT
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    # -------------------------
    # Font path resolver (ROBUST)
    # -------------------------
    dentis_dir = Path(__file__).resolve().parent  # .../dentis
    candidates_regular: List[Path] = [
        dentis_dir / "fonts" / "DejaVuSans.ttf",
        dentis_dir / "fonts" / "ttf" / "DejaVuSans.ttf",
        dentis_dir / "fonts" / "dejavu" / "DejaVuSans.ttf",
    ]
    candidates_bold: List[Path] = [
        dentis_dir / "fonts" / "DejaVuSans-Bold.ttf",
        dentis_dir / "fonts" / "ttf" / "DejaVuSans-Bold.ttf",
        dentis_dir / "fonts" / "dejavu" / "DejaVuSans-Bold.ttf",
    ]

    # Matplotlib varsa DejaVu oradan da bulunabilir
    try:
        import matplotlib
        mpl_dir = Path(matplotlib.__file__).resolve().parent
        candidates_regular.append(mpl_dir / "mpl-data" / "fonts" / "ttf" / "DejaVuSans.ttf")
        candidates_bold.append(mpl_dir / "mpl-data" / "fonts" / "ttf" / "DejaVuSans-Bold.ttf")
    except Exception:
        pass

    # Windows fontları (Türkçe destekler)
    win_fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    candidates_regular += [
        win_fonts / "arial.ttf",
        win_fonts / "ARIAL.TTF",
        win_fonts / "segoeui.ttf",
        win_fonts / "SEGOEUI.TTF",
        win_fonts / "calibri.ttf",
        win_fonts / "CALIBRI.TTF",
    ]
    # Bold alternatifleri (bulunamazsa normal kullanılacak)
    candidates_bold += [
        win_fonts / "arialbd.ttf",
        win_fonts / "ARIALBD.TTF",
        win_fonts / "segoeuib.ttf",
        win_fonts / "SEGOEUIB.TTF",
        win_fonts / "calibrib.ttf",
        win_fonts / "CALIBRIB.TTF",
    ]

    def find_first(paths: List[Path]) -> Optional[Path]:
        for p in paths:
            try:
                if p.exists() and p.is_file():
                    return p
            except Exception:
                continue
        return None

    font_regular = find_first(candidates_regular)
    font_bold = find_first(candidates_bold)

    if font_regular is None:
        raise FileNotFoundError(
            "Türkçe karakter destekleyen bir TTF font bulunamadı.\n"
            "Şunlardan birini yap:\n"
            f"1) {dentis_dir / 'fonts'} içine DejaVuSans.ttf koy\n"
            "2) Windows Fonts klasöründe arial.ttf var mı kontrol et\n"
            "3) matplotlib yüklü ise DejaVu otomatik bulunur"
        )

    # -------------------------
    # Register fonts
    # -------------------------
    # Not: aynı isimle tekrar register edilirse ReportLab bazen hata atar; try/except ile güvenli.
    try:
        pdfmetrics.registerFont(TTFont("Dentis-Regular", str(font_regular)))
    except Exception:
        pass

    if font_bold is not None:
        try:
            pdfmetrics.registerFont(TTFont("Dentis-Bold", str(font_bold)))
            BOLD_NAME = "Dentis-Bold"
        except Exception:
            BOLD_NAME = "Dentis-Regular"
    else:
        BOLD_NAME = "Dentis-Regular"

    REG_NAME = "Dentis-Regular"

    # ✅ KRİTİK: family mapping (bold/italic markup düşmesin)
    try:
        pdfmetrics.registerFontFamily(
            "Dentis",
            normal=REG_NAME,
            bold=BOLD_NAME,
            italic=REG_NAME,
            boldItalic=BOLD_NAME,
        )
    except Exception:
        pass

    # -------------------------
    # Document
    # -------------------------
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title="Dentis - Sonuç Raporu",
    )

    styles = getSampleStyleSheet()

    title = ParagraphStyle(
        "DentisTitle",
        parent=styles["Title"],
        fontName=BOLD_NAME,
        fontSize=18,
        leading=22,
        spaceAfter=8,
    )
    h2 = ParagraphStyle(
        "DentisH2",
        parent=styles["Heading2"],
        fontName=BOLD_NAME,
        fontSize=12.5,
        leading=16,
        spaceBefore=10,
        spaceAfter=6,
    )
    body = ParagraphStyle(
        "DentisBody",
        parent=styles["BodyText"],
        fontName=REG_NAME,
        fontSize=10.2,
        leading=14,
    )
    small = ParagraphStyle(
        "DentisSmall",
        parent=styles["BodyText"],
        fontName=REG_NAME,
        fontSize=9.2,
        leading=12,
        textColor=colors.HexColor("#334155"),
    )

    # -------------------------
    # Tables
    # -------------------------
    def kv_table(title_text: str, data: Dict[str, Any]) -> Table:
        rows = [[Paragraph(f"<font name='{BOLD_NAME}'>{title_text}</font>", body), ""]]
        for k, v in (data or {}).items():
            rows.append([str(k), "-" if v is None else str(v)])

        t = Table(rows, colWidths=[62 * mm, 110 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), BOLD_NAME),
            ("FONTSIZE", (0, 0), (-1, 0), 10.5),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 8),

            ("GRID", (0, 1), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ("BACKGROUND", (0, 1), (-1, -1), colors.white),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("FONTNAME", (0, 1), (-1, -1), REG_NAME),
            ("FONTSIZE", (0, 1), (-1, -1), 9.6),
            ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#0f172a")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        return t

    def detection_table(dets: List[Dict[str, Any]]) -> Table:
        header = ["ID", "Etiket", "Güven", "Risk", "Kutu (x1,y1,x2,y2)"]
        rows = [header]

        def risk_of(conf: float) -> str:
            if conf >= 0.60:
                return "Yüksek"
            if conf >= 0.35:
                return "Orta"
            return "Düşük"

        for i, d in enumerate(sorted(dets or [], key=lambda x: x.get("conf", 0), reverse=True), 1):
            conf = float(d.get("conf", 0.0))
            rows.append([
                str(i),
                str(d.get("label", "-")),
                f"{conf:.3f}",
                risk_of(conf),
                str(d.get("xyxy", "-")),
            ])

        t = Table(rows, colWidths=[10 * mm, 35 * mm, 18 * mm, 18 * mm, 91 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0b3a5a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), BOLD_NAME),
            ("FONTSIZE", (0, 0), (-1, 0), 9.8),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 7),

            ("GRID", (0, 1), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("FONTNAME", (0, 1), (-1, -1), REG_NAME),
            ("FONTSIZE", (0, 1), (-1, -1), 9.2),
            ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#0f172a")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        return t

    # -------------------------
    # Images
    # -------------------------
    def add_image_block(title_text: str, png_bytes: Optional[bytes]) -> List[Any]:
        if not png_bytes:
            return [Paragraph(f"<font name='{BOLD_NAME}'>{title_text}:</font> Görsel yok.", small), Spacer(1, 6)]

        bio = io.BytesIO(png_bytes)
        img_reader = ImageReader(bio)

        max_w = (A4[0] - doc.leftMargin - doc.rightMargin)
        max_h = 110 * mm

        iw, ih = img_reader.getSize()
        scale = min(max_w / iw, max_h / ih)

        rl_img = RLImage(io.BytesIO(png_bytes), width=iw * scale, height=ih * scale)
        return [
            Paragraph(title_text, h2),
            rl_img,
            Spacer(1, 8),
        ]

    # -------------------------
    # Content
    # -------------------------
    summary = report.get("summary", {}) or {}
    dets = report.get("detections", []) or []
    meta = report.get("meta", {}) or {}
    images = report.get("images", {}) or {}

    now = datetime.now().strftime("%d.%m.%Y %H:%M")

    story: List[Any] = []
    story.append(Paragraph("Dentis • Çürük Tespiti Sonuç Raporu", title))
    story.append(Paragraph(f"<font name='{BOLD_NAME}'>Rapor Tarihi:</font> {now}", body))
    story.append(Spacer(1, 8))

    warn_text = (
        f"<font name='{BOLD_NAME}'>Önemli:</font> "
        "Bu rapor eğitim/araştırma amaçlıdır. Klinik teşhis yerine geçmez. "
        "Kesin değerlendirme için diş hekimine başvurunuz."
    )
    warn = Table(
        [[Paragraph(warn_text, body)]],
        colWidths=[A4[0] - doc.leftMargin - doc.rightMargin],
    )
    warn.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff7ed")),
        ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#fdba74")),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(warn)
    story.append(Spacer(1, 10))

    story.append(Paragraph("Özet", h2))
    story.append(kv_table("Rapor Özeti", summary))
    story.append(Spacer(1, 10))

    quality = meta.get("quality") if isinstance(meta, dict) else None

    story.append(Paragraph("Model ve Analiz Ayarları", h2))
    meta_safe = {}
    for k in ["model_path", "conf", "iou", "imgsz", "max_det", "min_box_px"]:
        if isinstance(meta, dict) and k in meta:
            meta_safe[k] = meta.get(k)
    story.append(kv_table("Kullanılan Ayarlar", meta_safe))
    story.append(Spacer(1, 8))

    if isinstance(quality, dict) and quality:
        q_safe = {}
        for k in ["score", "level", "width", "height", "blur_var", "brightness", "contrast"]:
            if k in quality:
                q_safe[k] = quality.get(k)
        story.append(Paragraph("Görüntü Kalite Ölçümleri", h2))
        story.append(kv_table("Kalite Metrikleri", q_safe))
        story.append(Spacer(1, 8))

    story.append(PageBreak())

    story.extend(add_image_block("Orijinal Görsel", images.get("original_png")))
    story.extend(add_image_block("Tespitli Görsel", images.get("annotated_png")))
    story.append(PageBreak())

    story.append(Paragraph("Detaylı Tespit Listesi", h2))
    if not dets:
        story.append(Paragraph("Bu ayarlarda tespit bulunamadı.", body))
    else:
        chunk_size = 28
        for idx in range(0, len(dets), chunk_size):
            chunk = dets[idx: idx + chunk_size]
            story.append(detection_table(chunk))
            if idx + chunk_size < len(dets):
                story.append(PageBreak())

    doc.build(story)
    return buf.getvalue()

