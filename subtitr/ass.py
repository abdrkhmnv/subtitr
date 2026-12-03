"""So'zlar (Whisper) + dizayn → ASS subtitr fayli (libass/ffmpeg uchun)."""
from __future__ import annotations

from .styles import Style

PAUSE = 0.6
HOLD = 0.4                         # ibora oxirgi so'zdan keyin shuncha turadi (keyingisigacha)
_END = (".", "?", "!", "…", ",", ";", ":")


# ---------- yordamchilar ----------
def _ass_color(hex_rgb: str, alpha: int = 0) -> str:
    h = hex_rgb.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


def _ts(t: float) -> str:
    t = max(0.0, t)
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _esc(text: str) -> str:
    return text.replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", " ")


def _upper(text: str) -> str:
    # o‘/g‘ dagi belgi o'zgarmaydi; i → I (turkcha İ emas)
    return text.upper()


# ---------- iboralarga bo'lish ----------
def chunk_words(words: list[dict], style: Style) -> list[list[dict]]:
    chunks, cur = [], []
    for i, w in enumerate(words):
        if cur:
            gap = w["start"] - cur[-1]["end"]
            text_len = sum(len(x["text"]) + 1 for x in cur) + len(w["text"])
            prev_end = cur[-1]["text"].rstrip("\"'»”)").endswith(_END) or cur[-1].get("seg_end")
            if len(cur) >= style.max_words or text_len > style.max_chars or gap > PAUSE or \
                    (prev_end and len(cur) >= max(1, style.max_words // 2)):
                chunks.append(cur)
                cur = []
        cur.append(w)
    if cur:
        chunks.append(cur)
    return chunks


def _timings(chunks: list[list[dict]]) -> list[tuple[float, float]]:
    out = []
    for i, c in enumerate(chunks):
        start = c[0]["start"]
        end = c[-1]["end"] + HOLD
        if i + 1 < len(chunks):
            end = min(end, chunks[i + 1][0]["start"])
        out.append((start, max(end, c[-1]["end"])))
    return out


# ---------- fayl ----------
def header(style: Style, width: int, height: int) -> str:
    u = 0.07 * min(width, height)
    vertical = height > width
    if style.low:
        margin_v = int(height * (0.17 if vertical else 0.05))
    else:
        margin_v = int(height * (0.27 if vertical else 0.08))
    margin_lr = int(width * 0.06)
    fs = round(u * style.size)
    bord = round(u * (style.box_pad if style.box else style.outline), 1)
    shad = round(u * style.shadow, 1)
    border_style = 3 if style.box else 1
    outline_col = _ass_color(style.box_color, style.box_alpha) if style.box else _ass_color(style.outline_color)
    back = _ass_color(style.shadow_color, style.shadow_alpha)
    main = (f"Style: Main,{style.font},{fs},{_ass_color(style.color)},{_ass_color(style.active_color)},"
            f"{outline_col},{back},0,0,0,0,100,100,0,0,{border_style},{bord},{shad},2,"
            f"{margin_lr},{margin_lr},{margin_v},1")
    extra = ""
    if style.mode == "popbox":
        pad = round(u * 0.14, 1)
        extra += (f"\nStyle: Box,{style.font},{fs},&HFF000000,&HFF000000,"
                  f"{_ass_color(style.active_color)},&HFF000000,0,0,0,0,100,100,0,0,3,{pad},0,2,"
                  f"{margin_lr},{margin_lr},{margin_v},1")
    if style.glow:
        extra += (f"\nStyle: Glow,{style.font},{fs},&HFF000000,&HFF000000,"
                  f"{_ass_color(style.glow, 0x30)},&HFF000000,0,0,0,0,100,100,0,0,1,{round(u * 0.22, 1)},0,2,"
                  f"{margin_lr},{margin_lr},{margin_v},1")
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{main}{extra}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _word_text(w: dict, style: Style) -> str:
    t = _esc(w["text"])
    return _upper(t) if style.upper else t


def _line(chunk: list[dict], style: Style, active: int | None, layer: str = "main") -> str:
    """Iborani ASS matniga aylantiradi; active — aytilayotgan so'z indeksi."""
    parts = []
    for i, w in enumerate(chunk):
        t = _word_text(w, style)
        is_act = active is not None and i == active
        scale = style.active_scale if is_act and style.active_scale != 100 else None
        sc_on = f"\\fscx{scale}\\fscy{scale}" if scale else ""
        sc_off = "\\fscx100\\fscy100" if scale else ""
        if layer == "box":
            # faqat aytilayotgan so'z ostida quti ko'rinadi
            a = "\\3a&H00&" if is_act else "\\3a&HFF&"
            parts.append(f"{{{a}{sc_on}}}{t}{{\\3a&HFF&{sc_off}}}")
        elif style.mode == "color" and is_act:
            parts.append(f"{{\\c{_ass_color(style.active_color)}{sc_on}}}{t}{{\\c{_ass_color(style.color)}{sc_off}}}")
        elif style.mode == "dim" and active is not None and not is_act:
            parts.append(f"{{\\1a&H{style.dim_alpha:02X}&}}{t}{{\\1a&H00&}}")
        elif style.mode == "popbox" and is_act:
            parts.append(f"{{{sc_on}\\bord0}}{t}{{{sc_off}\\r}}")
        else:
            parts.append(f"{{{sc_on}}}{t}{{{sc_off}}}" if sc_on else t)
    return " ".join(parts)


def events(words: list[dict], style: Style) -> list[str]:
    chunks = chunk_words(words, style)
    times = _timings(chunks)
    lines = []
    for chunk, (c_start, c_end) in zip(chunks, times):
        highlight = style.mode != "none"
        if not highlight:
            spans = [(c_start, c_end, None)]
        else:
            spans = []
            for i, w in enumerate(chunk):
                s = c_start if i == 0 else w["start"]
                e = chunk[i + 1]["start"] if i + 1 < len(chunk) else c_end
                if e > s:
                    spans.append((s, e, i))
        for k, (s, e, act) in enumerate(spans):
            anim = "{\\fscx80\\fscy80\\t(0,90,\\fscx100\\fscy100)}" if style.pop_in and k == 0 else ""
            if style.glow:
                lines.append(f"Dialogue: 0,{_ts(s)},{_ts(e)},Glow,,0,0,0,,{{\\blur6}}{anim}{_line(chunk, style, act)}")
            if style.mode == "popbox" and act is not None:
                lines.append(f"Dialogue: 0,{_ts(s)},{_ts(e)},Box,,0,0,0,,{anim}{_line(chunk, style, act, 'box')}")
            lines.append(f"Dialogue: 1,{_ts(s)},{_ts(e)},Main,,0,0,0,,{anim}{_line(chunk, style, act)}")
    return lines


def build(words: list[dict], style: Style, width: int, height: int) -> str:
    return header(style, width, height) + "\n".join(events(words, style)) + "\n"


def preview(chunk: list[dict], style: Style, width: int, height: int, active: int = 1) -> str:
    """Bitta kadr uchun: ibora 0..10 s davomida, `active`-so'z yoritilgan holda."""
    active = min(active, len(chunk) - 1) if style.mode != "none" else None
    parts = []
    if style.glow:
        parts.append(f"Dialogue: 0,{_ts(0)},{_ts(10)},Glow,,0,0,0,,{{\\blur6}}{_line(chunk, style, active)}")
    if style.mode == "popbox":
        parts.append(f"Dialogue: 0,{_ts(0)},{_ts(10)},Box,,0,0,0,,{_line(chunk, style, active, 'box')}")
    parts.append(f"Dialogue: 1,{_ts(0)},{_ts(10)},Main,,0,0,0,,{_line(chunk, style, active)}")
    return header(style, width, height) + "\n".join(parts) + "\n"
