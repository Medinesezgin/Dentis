from pathlib import Path

def project_root() -> Path:
    # dentis/config.py -> dentis -> proje kökü
    return Path(__file__).resolve().parents[1]

def default_model_path() -> Path:
    return project_root() / "saved_models" / "best.pt"
