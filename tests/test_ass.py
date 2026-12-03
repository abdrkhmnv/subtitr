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
    assert len(styles.STYLES) == 8


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
