# dentis/utils.py
import base64
from typing import List, Dict
import pandas as pd

def bytes_to_data_uri(png_bytes: bytes) -> str:
    b64 = base64.b64encode(png_bytes).decode("utf-8")
    return f"data:image/png;base64,{b64}"

def detections_to_df(dets: List[Dict]) -> pd.DataFrame:
    if not dets:
        return pd.DataFrame(columns=["ID","Bölge","Güven","Seviye","Risk"])
    rows = []
    for i, d in enumerate(sorted(dets, key=lambda x: x["conf"], reverse=True), start=1):
        rows.append({
            "ID": f"#{i}",
            "Bölge": d["region"],
            "Güven": round(d["conf"], 3),
            "Seviye": d["bucket"],
            "Risk": d["risk"],
        })
    return pd.DataFrame(rows)
