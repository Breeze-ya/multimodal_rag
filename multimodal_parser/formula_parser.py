import re


FORMULA_PATTERN = re.compile(r"(?=.*=)(?=.*[+\-*/^()])[\w\s_{}\\+\-*/^().=<>]+")


def extract_formula_lines(text: str) -> list[str]:
    """从页面文本中提取疑似公式行。"""
    formulas = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if FORMULA_PATTERN.fullmatch(line) or ("公式" in line and "=" in line):
            formulas.append(line)
    return list(dict.fromkeys(formulas))
