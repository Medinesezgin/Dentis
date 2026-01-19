# dentis/cases.py
from __future__ import annotations

import io
import json
import shutil
import zipfile
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional

CASES_DIR = Path("cases")


# -----------------------------
# JSON helpers
# -----------------------------
def _read_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# -----------------------------
# Naming / listing
# -----------------------------
def _safe_zip_folder_name(case_dir: Path) -> str:
    """
    Windows path limitine takılmamak için ZIP içinde kısa klasör adı üretir.
    Format: case_<10hex>
    """
    meta_path = case_dir / "meta.json"
    base = case_dir.name

    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            created_at = str(meta.get("created_at", ""))
            image_name = str(meta.get("image_name", ""))
            base = f"{created_at}|{image_name}|{case_dir.name}"
        except Exception:
            pass

    h = hashlib.sha1(base.encode("utf-8", errors="ignore")).hexdigest()[:10]
    return f"case_{h}"


def list_cases(limit: int = 200) -> List[Path]:
    if not CASES_DIR.exists():
        return []
    items = [p for p in CASES_DIR.iterdir() if p.is_dir()]
    items.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return items[:limit]


def get_case_dir(case_name: str) -> Path:
    if not case_name or not str(case_name).strip():
        raise ValueError("case_name boş olamaz.")
    return CASES_DIR / case_name


# -----------------------------
# PDF name normalize (report -> report.pdf)
# -----------------------------
def normalize_report_pdf(case_dir: Path) -> Optional[Path]:
    """
    Bazı kayıtlarda PDF 'report' (uzantısız) olarak kalabiliyor.
    - report.pdf varsa döndürür
    - report varsa report.pdf'e taşır/kopyalar
    - yoksa klasördeki ilk .pdf'i döndürür (varsa)
    """
    if isinstance(case_dir, str):
        case_dir = Path(case_dir)

    pdf = case_dir / "report.pdf"
    if pdf.exists():
        return pdf

    noext = case_dir / "report"
    if noext.exists() and noext.is_file():
        try:
            noext.replace(pdf)  # move
        except Exception:
            try:
                pdf.write_bytes(noext.read_bytes())
                noext.unlink(missing_ok=True)
            except Exception:
                return None
        return pdf

    try:
        any_pdf = next(iter(case_dir.glob("*.pdf")), None)
        return any_pdf
    except Exception:
        return None


# -----------------------------
# CRUD
# -----------------------------
def delete_case(case_name: str) -> None:
    case_dir = get_case_dir(case_name)
    if case_dir.exists() and case_dir.is_dir():
        shutil.rmtree(case_dir, ignore_errors=True)


def delete_all_cases() -> None:
    if not CASES_DIR.exists():
        return
    for p in CASES_DIR.iterdir():
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)


def update_case_note(case_name: str, note: str = "", tag: str = "") -> None:
    """
    meta.json içine patient.note ve patient.tag alanlarını yazar.
    """
    case_dir = get_case_dir(case_name)
    meta_path = case_dir / "meta.json"

    meta = _read_json(meta_path)

    patient = meta.get("patient")
    if not isinstance(patient, dict):
        patient = {}

    patient["note"] = note or ""
    patient["tag"] = tag or ""
    meta["patient"] = patient

    _write_json(meta_path, meta)


# -----------------------------
# SAVE CASE (pages/1_Çürük_Tespiti.py bunu import ediyor)
# -----------------------------
def save_case(
    *,
    case_name: str,
    meta: Dict[str, Any],
    detections: List[Dict[str, Any]],
    original_png: Optional[bytes] = None,
    annotated_png: Optional[bytes] = None,
    pdf_bytes: Optional[bytes] = None,
) -> Path:
    """
    Bir vakayı cases/<case_name>/ altına kaydeder.

    Dosyalar:
      - meta.json
      - detections.json
      - original.png (opsiyonel)
      - annotated.png (opsiyonel)
      - report.pdf (opsiyonel)

    DÖNÜŞ: kaydedilen vaka klasörü Path
    """
    if not case_name or not str(case_name).strip():
        raise ValueError("case_name boş olamaz.")

    case_dir = CASES_DIR / case_name
    case_dir.mkdir(parents=True, exist_ok=True)

    # meta / detections
    _write_json(case_dir / "meta.json", meta if isinstance(meta, dict) else {})
    _write_json(case_dir / "detections.json", {"detections": detections or []})

    # images
    if original_png:
        (case_dir / "original.png").write_bytes(original_png)
    if annotated_png:
        (case_dir / "annotated.png").write_bytes(annotated_png)

    # pdf
    if pdf_bytes:
        (case_dir / "report.pdf").write_bytes(pdf_bytes)
    else:
        # Eski sistemde "report" diye kalmış olabilir; normalize etmeyi dene
        normalize_report_pdf(case_dir)

    return case_dir


# -----------------------------
# ZIP
# -----------------------------
def zip_case(case_dir: Path) -> bytes:
    """
    Tek vaka klasörünü ZIP'ler.
    ZIP içinde klasör adı: kısa güvenli ad (case_<hash>)
    Ayrıca manifest.json eklenir.
    """
    if isinstance(case_dir, str):
        case_dir = Path(case_dir)

    if not case_dir.exists() or not case_dir.is_dir():
        raise FileNotFoundError(f"Case klasörü yok: {case_dir}")

    normalize_report_pdf(case_dir)

    safe_root = _safe_zip_folder_name(case_dir)
    files = [p for p in case_dir.rglob("*") if p.is_file()]

    manifest = {
        "zip_root": safe_root,
        "original_case_dir_name": case_dir.name,
        "files": [f.relative_to(case_dir).as_posix() for f in files],
    }

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{safe_root}/manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        for f in files:
            arcname = f"{safe_root}/{f.relative_to(case_dir).as_posix()}"
            zf.write(f, arcname=arcname)

    return buf.getvalue()


def zip_all_cases(limit: int = 200) -> bytes:
    """
    Tüm vakaları tek ZIP'e toplar.
    Her vaka ZIP içinde kısa klasör adıyla yer alır.
    Root'a da manifest_all.json eklenir.
    """
    cases = list_cases(limit=limit)

    buf = io.BytesIO()
    manifest_all: Dict[str, Any] = {"cases": []}

    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for case_dir in cases:
            normalize_report_pdf(case_dir)

            safe_root = _safe_zip_folder_name(case_dir)
            files = [p for p in case_dir.rglob("*") if p.is_file()]

            case_manifest = {
                "zip_root": safe_root,
                "original_case_dir_name": case_dir.name,
                "files": [p.relative_to(case_dir).as_posix() for p in files],
            }

            zf.writestr(
                f"{safe_root}/manifest.json",
                json.dumps(case_manifest, ensure_ascii=False, indent=2),
            )

            for f in files:
                arcname = f"{safe_root}/{f.relative_to(case_dir).as_posix()}"
                zf.write(f, arcname=arcname)

            manifest_all["cases"].append(case_manifest)

        zf.writestr("manifest_all.json", json.dumps(manifest_all, ensure_ascii=False, indent=2))

    return buf.getvalue()
