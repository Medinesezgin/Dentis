# dentis/state.py
import io
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

import streamlit as st


@dataclass
class DentisState:
    analyzed: bool = False
    image_name: str = ""
    original_bytes: bytes = b""
    annotated_bytes: bytes = b""
    detections: List[Dict[str, Any]] = field(default_factory=list)
    meta: Dict[str, Any] = field(default_factory=dict)

    # ✅ yeni (vaka kaydı)
    last_case_id: str = ""
    last_case_dir: str = ""


def init_state():
    if "dentis" not in st.session_state:
        st.session_state.dentis = DentisState()


def reset_state() -> None:
    st.session_state.dentis = DentisState()





# import io
# from dataclasses import dataclass, field
# from typing import List, Dict, Any, Optional

# import streamlit as st


# @dataclass
# class DentisState:
#     analyzed: bool = False
#     image_name: str = ""
#     original_bytes: bytes = b""
#     annotated_bytes: bytes = b""
#     detections: List[Dict[str, Any]] = field(default_factory=list)
#     meta: Dict[str, Any] = field(default_factory=dict)


# def init_state():
#     if "dentis" not in st.session_state:
#         st.session_state.dentis = DentisState()
# # -> None

# def reset_state() -> None:
#     st.session_state.dentis = DentisState()
