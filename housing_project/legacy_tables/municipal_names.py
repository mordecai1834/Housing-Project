import re


def normalize_muni_name(name_str: str) -> str:
    s = str(name_str).lower().strip()
    s = re.sub(r"\b(city of|village of|town of|city|village|town|cdp|t|v|c)\b", "", s).strip()
    s = re.sub(r"[,.\-]", "", s).strip()
    return s
