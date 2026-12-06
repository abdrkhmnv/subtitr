"""GitHub Actions ichida ishlaydi: botdan kelgan topshiriqni bajaradi.

Bosqichlar:
  preview — videoni yuklaydi, nutqni taniydi (keshga saqlaydi), 9 ta dizayn
            namunasini rasm qilib yuboradi va tanlash tugmalarini chiqaradi;
  render  — tanlangan dizayn bilan butun videoga subtitr yozib, qaytaradi.

Muhit o'zgaruvchilari (workflow beradi):
  TG_BOT_TOKEN, JOB_PHASE, JOB_KEY ("<pending_id>-<tasodifiy>"), JOB_SRC_KIND (tg|url),
  JOB_SRC, JOB_LANG (auto|uz|ru|en), JOB_STYLE (1..9), JOB_POS (auto|top|bottom), JOB_CHAT, JOB_STATUS_ID, JOB_REPLY_TO
"""
from __future__ import annotations

import html
import json
import logging
import os
import re
import shutil
import sys
import tempfile
import traceback

from . import ass, media, styles
from .telegram import Telegram

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger("subtitr")

MAX_DURATION = 10 * 60
CACHE_DIR = "cache"
POS_LABELS = {"auto": "Avto", "top": "⬆️ Tepada", "bottom": "⬇️ Pastda"}   # bot tugmalari bilan bir xil
LANG_NAMES = {"uz": "o‘zbek", "ru": "rus", "en": "ingliz", "tr": "turk", "kk": "qozoq", "ky": "qirg‘iz",
              "tg": "tojik", "ar": "arab"}


def fmt(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 60}:{sec % 60:02d}"


def design_keyboard(pid: int, pos: str) -> list[list[dict]]:
    """telegram/tgcloud/lib/keyboard.js dagi designKeyboard() bilan bir xil."""
    rows = []
    for i, st in enumerate(styles.STYLES, 1):
        b = {"text": f"{i} · {st.name}", "callback_data": f"d:{i}:{pid}"}
        if i % 2:
            rows.append([b])
        else:
            rows[-1].append(b)
    rows.append([{"text": ("✅ " if k == pos else "") + label, "callback_data": f"p:{k}:{pid}"}
                 for k, label in POS_LABELS.items()])
    return rows


def friendly(err: Exception) -> str:
    m = str(err)
    if "Sign in to confirm" in m or "not a bot" in m:
        return "YouTube serverni to‘sib qo‘ydi — repo Secrets’ga <code>YT_COOKIES</code> qo‘shing (README)."
    if "file is too big" in m.lower():
        return "Fayl 20 MB dan katta — Telegram botga bundan kattasini bermaydi. Havola yuboring yoki siqib yuboring."
    if "uzun" in m or "playlist" in m.lower() or "ro‘yxat" in m:
        return html.escape(m)
    return "Kutilmagan xato: <code>" + html.escape(m[-300:]) + "</code>"


class Job:
    def __init__(self, env: dict):
        self.token = env["TG_BOT_TOKEN"]
        self.phase = env.get("JOB_PHASE", "preview")
        self.key = env.get("JOB_KEY", "")
        if not re.fullmatch(r"\d{1,12}-[A-Za-z0-9]{6,32}", self.key):
            raise ValueError("JOB_KEY noto‘g‘ri")
        self.pid = int(self.key.split("-")[0])
        self.src_kind = env.get("JOB_SRC_KIND", "tg")
        self.src = env.get("JOB_SRC", "")
        lang = env.get("JOB_LANG", "auto")
        self.lang = None if lang in ("", "auto") else lang
        self.pos = env.get("JOB_POS") if env.get("JOB_POS") in styles.POSITIONS else "auto"
        self.style = styles.placed(styles.get(env.get("JOB_STYLE") or 1), self.pos)
        self.tg = Telegram(self.token, int(env["JOB_CHAT"]), int(env.get("JOB_STATUS_ID") or 0),
                           int(env.get("JOB_REPLY_TO") or 0))
        self.work = tempfile.mkdtemp(prefix="subtitr_")
        self.cache_path = os.path.join(CACHE_DIR, f"{self.key}.json")

    # ---------- umumiy ----------
    def fetch(self) -> str:
        self.tg.status("⬇️ Video yuklanmoqda…")
        if self.src_kind == "tg":
            if not re.fullmatch(r"[\w\-]{10,300}", self.src):
                raise ValueError("file_id noto‘g‘ri")
            path = media.download_telegram(self.token, self.src, self.work)
        else:
            if not re.fullmatch(r"https?://\S{4,500}", self.src):
                raise ValueError("havola noto‘g‘ri")
            path = media.download_url(self.src, self.work, MAX_DURATION, cookies="cookies.txt")
        info = media.probe(path)
        if info["duration"] > MAX_DURATION + 5:
            raise RuntimeError(f"Video juda uzun ({fmt(info['duration'])}). Ko‘pi bilan {MAX_DURATION // 60} daqiqa.")
        if not info["width"]:
            raise RuntimeError("Faylda video topilmadi.")
        return path

    def words(self, path: str) -> tuple[list[dict], str]:
        if os.path.exists(self.cache_path):
            with open(self.cache_path, encoding="utf-8") as f:
                d = json.load(f)
            log.info("Transkript keshdan olindi (%d so'z)", len(d["words"]))
            return d["words"], d.get("lang", "")
        self.tg.status("🧠 Nutq tanilmoqda…" + (" (o‘zbek tili — biroz uzoqroq)" if self.lang == "uz" else ""))
        from .transcribe import transcribe
        words, lang = transcribe(path, self.lang)
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(self.cache_path, "w", encoding="utf-8") as f:
            json.dump({"words": words, "lang": lang}, f, ensure_ascii=False)
        return words, lang

    # ---------- preview ----------
    def preview(self):
        src = self.fetch()
        words, lang = self.words(src)
        if not words:
            self.tg.status("😕 Videoda nutq topilmadi — subtitr qo‘yadigan gap yo‘q.")
            return
        info = media.probe(src)
        w, h = media.target_size(info["width"], info["height"])

        # namunalar uchun: nutqning taxminan uchdan bir qismidagi so'z
        pivot = len(words) // 3
        t = min(words[pivot]["start"] + 0.05, max(0.0, info["duration"] - 0.1))
        self.tg.status("🎨 Dizayn namunalari tayyorlanmoqda…")
        photos = []
        for i, st in enumerate(styles.STYLES, 1):
            st = styles.placed(st, self.pos)
            chunks = ass.chunk_words(words, st)
            chunk, active = chunks[0], 0
            for c in chunks:
                if c[0]["start"] <= words[pivot]["start"] <= c[-1]["end"]:
                    chunk = c
                    active = next((k for k, x in enumerate(c) if x is words[pivot] or x == words[pivot]), 0)
                    break
            ass_path = os.path.join(self.work, f"p{i}.ass")
            with open(ass_path, "w", encoding="utf-8") as f:
                f.write(ass.preview(chunk, st, w, h, active=active))
            out = os.path.join(self.work, f"p{i}.jpg")
            media.frame_with_ass(src, t, ass_path, w, h, out)
            photos.append((out, f"{i} · {st.name} — {st.hint}"))
        if not self.tg.send_album(photos):
            raise RuntimeError("Namunalarni yuborib bo‘lmadi")

        self.tg.send_text("👆 <b>Dizaynni tanlang.</b>\nBir nechtasini ketma-ket sinab ko‘rishingiz mumkin — "
                          "nutq qayta tanilmaydi.\n📍 Pastdagi qatorda subtitrni <b>tepaga</b> yoki <b>pastga</b> "
                          "qo‘yishni tanlaysiz (<i>Avto</i> — dizaynning o‘zi qayerda bo‘lsa).",
                          design_keyboard(self.pid, self.pos))
        lang_txt = LANG_NAMES.get(lang, lang or "?")
        self.tg.status(f"✅ Nutq tanildi: {len(words)} ta so‘z, til — {lang_txt}. Dizaynni tanlang 👇")

    # ---------- render ----------
    def render(self):
        src = self.fetch()
        words, _ = self.words(src)
        if not words:
            self.tg.status("😕 Videoda nutq topilmadi.")
            return
        info = media.probe(src)
        w, h = media.target_size(info["width"], info["height"])
        self.tg.status(f"🎬 «{self.style.name}» dizayni bilan subtitr yozilmoqda ({fmt(info['duration'])})…")
        ass_path = os.path.join(self.work, "sub.ass")
        with open(ass_path, "w", encoding="utf-8") as f:
            f.write(ass.build(words, self.style, w, h))
        out = os.path.join(self.work, "subtitr.mp4")
        media.burn(src, ass_path, w, h, out)
        final = media.fit_telegram(out)
        if not final:
            self.tg.status("❌ Tayyor video 50 MB dan katta — Telegram orqali yuborib bo‘lmaydi. Qisqaroq video yuboring.")
            return
        fi = media.probe(final)
        self.tg.status("📤 Yuborilmoqda…")
        where = "" if self.pos == "auto" else " · " + POS_LABELS[self.pos]
        ok = self.tg.send_video(final, f"🎨 <b>{self.style.name}</b>{where} · {len(words)} so‘z", fi["width"], fi["height"],
                                int(round(fi["duration"])))
        self.tg.status("✅ Tayyor! Boshqa dizaynni ham tanlab ko‘rishingiz mumkin 👆" if ok
                       else "❌ Videoni yuborib bo‘lmadi.")

    def run(self):
        try:
            self.preview() if self.phase == "preview" else self.render()
        finally:
            shutil.rmtree(self.work, ignore_errors=True)


def main():
    env = dict(os.environ)
    if not env.get("TG_BOT_TOKEN") or not env.get("JOB_CHAT"):
        sys.exit("TG_BOT_TOKEN va JOB_CHAT kerak")
    try:
        job = Job(env)
    except Exception as e:  # noqa: BLE001
        Telegram(env["TG_BOT_TOKEN"], int(env["JOB_CHAT"]), int(env.get("JOB_STATUS_ID") or 0)).status(
            "❌ Topshiriq ma’lumotlari noto‘g‘ri: " + html.escape(str(e)))
        sys.exit(1)
    try:
        job.run()
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        job.tg.status("❌ " + friendly(e))
        sys.exit(1)


if __name__ == "__main__":
    main()
