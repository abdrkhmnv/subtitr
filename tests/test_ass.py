"""python tests/test_ass.py — subtitr fayli to'g'ri tuzilishini tekshiradi."""
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from subtitr import ass, styles  # noqa: E402

WORDS = []
t = 0.3
for i, w in enumerate("salom do‘stlar bugun juda qiziq narsa. bu g‘oya hammaga yoqadi, keling boshlaymiz!".split()):
    WORDS.append({"start": t, "end": t + 0.3, "text": w, "seg_end": w.endswith((".", "!"))})
    t += 0.4


def test_chunks_respect_limits():
    for st in styles.STYLES:
        for c in ass.chunk_words(WORDS, st):
            assert len(c) <= st.max_words
            assert sum(len(w["text"]) for w in c) + len(c) - 1 <= st.max_chars or len(c) == 1


def test_sentence_breaks():
    st = styles.get("minimal")               # 9 so'zgacha sig'adi, lekin gap oxirida to'xtaydi
    first = ass.chunk_words(WORDS, st)[0]
    assert first[-1]["text"] == "narsa."     # gap oxirida bo'linadi


def test_every_style_renders_with_ffmpeg():
    d = tempfile.mkdtemp()
    for st in styles.STYLES:
        p = os.path.join(d, f"{st.key}.ass")
        open(p, "w", encoding="utf-8").write(ass.build(WORDS, st, 1080, 1920))
        txt = open(p, encoding="utf-8").read()
        assert "Dialogue:" in txt
        assert not re.search(r"\{[^}]*\{", txt), "ichma-ich qavslar"
        out = os.path.join(d, f"{st.key}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=gray:s=1080x1920:d=1",
                        "-vf", f"ass={p}:fontsdir={os.path.join(os.path.dirname(__file__), '..', 'fonts')}",
                        "-frames:v", "1", out], check=True)
        assert os.path.getsize(out) > 0


def test_get_by_index_and_key():
    assert styles.get(5).key == "karaoke"
    assert styles.get("8").key == "minimal"
    assert styles.get("neon").name == "Neon"
    assert styles.get(9).key == "lirik"
    assert len(styles.STYLES) == 9


LYRIC = []
t = 0.4
for w in "Хочу постоянно слышать твой голос утром. Не хочу отпускать тебя ни на минуту (Е-е-е)".split():
    LYRIC.append({"start": t, "end": t + 0.3, "text": w, "seg_end": w.endswith(".")})
    t += 0.4


def test_lyric_accents_skip_function_words():
    st = styles.get("lirik")
    for c in ass.chunk_words(LYRIC, st):
        for i in ass.lyric_accents(c):
            assert i > 0 and c[i]["text"].lower().strip(".,") not in ("тебя", "если", "просто")
            assert "(" not in c[i]["text"]


def test_lyric_top_line_is_wider():
    st = styles.get("lirik")
    chunk = ass.chunk_words(LYRIC, st)[0]
    brk = ass.lyric_breaks(chunk, st, 1080, 1080)
    assert len(brk) == 1
    k = next(iter(brk))
    top = " ".join(w["text"] for w in chunk[:k + 1])
    bottom = " ".join(w["text"] for w in chunk[k + 1:])
    assert len(top) >= len(bottom)


def test_lyric_words_fade_in_and_out():
    st = styles.get("lirik")
    txt = ass.build(LYRIC, st, 1080, 1920)
    main = [ln for ln in txt.splitlines() if ln.startswith("Dialogue: 1,")]
    assert main and all("\\blur" in ln and "\\t(" in ln for ln in main)
    assert ",8," in txt.split("Style: Main", 1)[1].splitlines()[0]   # tepada
    assert "\\N" in main[0]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
