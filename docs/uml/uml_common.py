"""Общие помощники для генерации UML-диаграмм (Graphviz + Mermaid). Запуск всего: python build_uml.py"""
import html
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
FONT = "DejaVu Sans"


def esc(s):
    return html.escape(str(s), quote=False)


def dot_render(name, src):
    """Сохраняет <name>.dot и рисует PNG (150 dpi) и SVG."""
    (OUT / f"{name}.dot").write_text(src, encoding="utf-8")
    for fmt, extra in (("png", ["-Gdpi=150"]), ("svg", [])):
        subprocess.run(["dot", f"-T{fmt}", *extra, str(OUT / f"{name}.dot"), "-o", str(OUT / f"{name}.{fmt}")], check=True)


def mmd_render(name, src, width=1600):
    (OUT / f"{name}.mmd").write_text(src, encoding="utf-8")
    cfg = HERE / "mermaid_config.json"
    cfg.write_text('{"theme":"default","themeVariables":{"fontFamily":"DejaVu Sans, Arial, sans-serif","fontSize":"15px"},'
                   '"sequence":{"mirrorActors":false,"useMaxWidth":false,"actorFontSize":15,"messageFontSize":14,"noteFontSize":13,"wrap":true,"width":170}}', encoding="utf-8")
    for fmt in ("png", "svg"):
        cmd = ["mmdc", "-i", str(OUT / f"{name}.mmd"), "-o", str(OUT / f"{name}.{fmt}"), "-c", str(cfg), "-b", "white", "-w", str(width)]
        if fmt == "png":
            cmd += ["-s", "2"]
        subprocess.run(cmd, check=True, capture_output=True)


HEAD = f'''graph [fontname="{FONT}", fontsize=12, pad=0.3, bgcolor=white];
node  [fontname="{FONT}", fontsize=11];
edge  [fontname="{FONT}", fontsize=10];
'''


def class_box(name, attrs=(), methods=(), stereo=None, fill="#FFF8DC", abstract=False, width=None):
    """HTML-таблица UML-класса: имя / атрибуты / операции."""
    title = f"<I>{esc(name)}</I>" if abstract else f"<B>{esc(name)}</B>"
    st = f'<FONT POINT-SIZE="9">«{esc(stereo)}»</FONT><BR/>' if stereo else ""
    a = "<BR ALIGN=\"LEFT\"/>".join(esc(x) for x in attrs) + ("<BR ALIGN=\"LEFT\"/>" if attrs else "")
    m = "<BR ALIGN=\"LEFT\"/>".join(esc(x) for x in methods) + ("<BR ALIGN=\"LEFT\"/>" if methods else "")
    w = f' WIDTH="{width}"' if width else ""
    return (f'<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="4" BGCOLOR="{fill}"{w}>'
            f'<TR><TD ALIGN="CENTER">{st}{title}</TD></TR>'
            f'<HR/><TR><TD ALIGN="LEFT" BALIGN="LEFT">{a or " "}</TD></TR>'
            f'<HR/><TR><TD ALIGN="LEFT" BALIGN="LEFT">{m or " "}</TD></TR></TABLE>>')


def obj_box(title, attrs, fill="#E8F4FF"):
    """UML-объект: заголовок «имя : Класс» подчёркнут, ниже значения атрибутов."""
    a = "<BR ALIGN=\"LEFT\"/>".join(esc(x) for x in attrs) + "<BR ALIGN=\"LEFT\"/>"
    return (f'<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="4" BGCOLOR="{fill}">'
            f'<TR><TD ALIGN="CENTER"><U><B>{esc(title)}</B></U></TD></TR><HR/>'
            f'<TR><TD ALIGN="LEFT" BALIGN="LEFT">{a}</TD></TR></TABLE>>')
