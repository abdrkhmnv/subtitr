"""ffmpeg/yt-dlp yordamchilari: manbani yuklash, o'lcham, kadr, subtitr yozish."""
import json
import logging
import os
import subprocess

log = logging.getLogger(__name__)

FONTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")
MAX_SIDE = 1080                    # kalta tomoni bundan katta bo'lsa kichraytiriladi
TG_LIMIT = 49 * 1024 * 1024


def probe(path: str) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height:stream_side_data=rotation:format=duration", "-of", "json", path],
        check=True, capture_output=True, text=True).stdout
    d = json.loads(out)
    st = (d.get("streams") or [{}])[0]
    w, h = int(st.get("width", 0)), int(st.get("height", 0))
    rot = 0
    for sd in st.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    if abs(rot) in (90, 270):
        w, h = h, w
    return {"width": w, "height": h, "duration": float(d.get("format", {}).get("duration", 0) or 0)}


def target_size(w: int, h: int) -> tuple[int, int]:
    """Kalta tomoni MAX_SIDE dan oshmaydigan, juft o'lchamlar."""
    short = min(w, h)
    if short > MAX_SIDE:
        k = MAX_SIDE / short
        w, h = w * k, h * k
    return int(w) // 2 * 2, int(h) // 2 * 2


def _filter_path(p: str) -> str:
    return p.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def ass_filter(ass_path: str, w: int, h: int) -> str:
    return (f"scale={w}:{h}:flags=lanczos,setsar=1,"
            f"ass='{_filter_path(ass_path)}':fontsdir='{_filter_path(FONTS_DIR)}'")


def frame_with_ass(src: str, t: float, ass_path: str, w: int, h: int, out: str):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", src,
                    "-frames:v", "1", "-vf", ass_filter(ass_path, w, h), "-q:v", "3", out], check=True)


def burn(src: str, ass_path: str, w: int, h: int, out: str, crf: int = 21):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src,
                    "-vf", ass_filter(ass_path, w, h), "-map", "0:v:0", "-map", "0:a:0?",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out], check=True)


def fit_telegram(path: str) -> str | None:
    """50 MB dan katta bo'lsa 720p ga siqadi; baribir katta bo'lsa None."""
    if os.path.getsize(path) <= TG_LIMIT:
        return path
    info = probe(path)
    w, h = info["width"], info["height"]
    k = 720 / min(w, h)
    small = path.replace(".mp4", "_s.mp4")
    for crf in (26, 30):
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", path,
                        "-vf", f"scale={int(w * k) // 2 * 2}:{int(h * k) // 2 * 2}",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
                        "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", small], check=True)
        if os.path.getsize(small) <= TG_LIMIT:
            return small
    return None


# ---------- manbani yuklash ----------
def download_telegram(token: str, file_id: str, out_dir: str, tries: int = 3) -> str:
    """Tarmoq uzilsa (Connection reset va h.k.) bir necha marta qayta urinadi."""
    import time

    import requests

    for attempt in range(1, tries + 1):
        try:
            return _download_telegram(token, file_id, out_dir)
        except (requests.ConnectionError, requests.Timeout) as e:
            if attempt == tries:
                raise
            log.warning("Telegram'dan yuklash uzildi (%s), %d-urinish…", type(e).__name__, attempt + 1)
            time.sleep(3 * attempt)


def _download_telegram(token: str, file_id: str, out_dir: str) -> str:
    import requests

    r = requests.get(f"https://api.telegram.org/bot{token}/getFile", params={"file_id": file_id}, timeout=60).json()
    if not r.get("ok"):
        raise RuntimeError("Telegram faylni bermadi: " + str(r.get("description")))
    fp = r["result"]["file_path"]
    out = os.path.join(out_dir, "source" + (os.path.splitext(fp)[1] or ".mp4"))
    with requests.get(f"https://api.telegram.org/file/bot{token}/{fp}", stream=True, timeout=300) as resp:
        resp.raise_for_status()
        with open(out, "wb") as f:
            for chunk in resp.iter_content(1 << 20):
                f.write(chunk)
    return out


def download_url(url: str, out_dir: str, max_duration: int, cookies: str | None = None) -> str:
    import yt_dlp

    opts = {"quiet": True, "noprogress": True,
            "format": "bv*[height<=1920][width<=1920]+ba/b",
            "merge_output_format": "mp4", "outtmpl": os.path.join(out_dir, "source.%(ext)s")}
    if cookies and os.path.exists(cookies):
        from .cookies import normalize
        normalize(cookies)
        opts["cookiefile"] = cookies
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
        if info.get("_type") == "playlist":
            raise RuntimeError("Bu ro‘yxat (playlist) — bitta video havolasini yuboring.")
        if (info.get("duration") or 0) > max_duration:
            raise RuntimeError(f"Video juda uzun ({int(info['duration'] // 60)} daq). "
                               f"Ko‘pi bilan {max_duration // 60} daqiqa.")
        ydl.extract_info(url, download=True)
    files = [f for f in os.listdir(out_dir) if f.startswith("source.") and not f.endswith((".part", ".ytdl"))]
    if not files:
        raise RuntimeError("Videoni yuklab bo‘lmadi")
    return os.path.join(out_dir, sorted(files, key=lambda f: not f.endswith(".mp4"))[0])
