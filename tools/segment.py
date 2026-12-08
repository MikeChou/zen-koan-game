"""把一段原文切成「句段」：在 。？！（及其後收引號）處切，且切點前引號必須成對。
供白話稿逐段對照使用（D-034）。只切不改：各段相接必須等於原文。"""
import re

OPEN, CLOSE = "「『", "」』"
PAIR = {"」": "「", "』": "『"}


def balanced(text):
    st = []
    for ch in text:
        if ch in OPEN:
            st.append(ch)
        elif ch in CLOSE:
            if not st or st[-1] != PAIR[ch]:
                return False
            st.pop()
    return not st


def segments(text):
    out, start = [], 0
    for m in re.finditer(r"[。？！][」』]*", text):
        e = m.end()
        if balanced(text[start:e]):
            out.append(text[start:e]); start = e
    if start < len(text):
        out.append(text[start:])
    assert "".join(out) == text
    return out
