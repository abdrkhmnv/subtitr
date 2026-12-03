"""Bot API bilan ishlash (GitHub Actions ichidan)."""
import json
import logging
import os

import requests

log = logging.getLogger(__name__)


class Telegram:
    def __init__(self, token: str, chat_id: int, status_id: int = 0, reply_to: int = 0):
        self.base = f"https://api.telegram.org/bot{token}/"
        self.chat_id = chat_id
        self.status_id = status_id
        self.reply_to = reply_to

    def call(self, method: str, data: dict, files=None, timeout=120) -> dict:
        r = requests.post(self.base + method, data=data, files=files, timeout=timeout)
        try:
            body = r.json()
        except ValueError:
            body = {"ok": False, "description": r.text[:200]}
        if not body.get("ok"):
            log.warning("Telegram %s: %s", method, body.get("description"))
        return body

    def _reply(self) -> dict:
        if not self.reply_to:
            return {}
        return {"reply_parameters": json.dumps({"message_id": self.reply_to, "allow_sending_without_reply": True})}

    def status(self, text: str):
        if self.status_id:
            res = self.call("editMessageText", {"chat_id": self.chat_id, "message_id": self.status_id,
                                                "text": text, "parse_mode": "HTML"})
            if res.get("ok") or "not modified" in str(res.get("description", "")):
                return
        res = self.call("sendMessage", {"chat_id": self.chat_id, "text": text, "parse_mode": "HTML", **self._reply()})
        if res.get("ok"):
            self.status_id = res["result"]["message_id"]

    def send_text(self, text: str, buttons: list[list[dict]] | None = None) -> dict:
        data = {"chat_id": self.chat_id, "text": text, "parse_mode": "HTML"}
        if buttons:
            data["reply_markup"] = json.dumps({"inline_keyboard": buttons})
        return self.call("sendMessage", data)

    def send_album(self, photos: list[tuple[str, str]]) -> bool:
        """photos: [(yo'l, izoh)] — ko'pi bilan 10 ta."""
        media, files, handles = [], {}, []
        try:
            for i, (path, caption) in enumerate(photos[:10]):
                name = f"p{i}"
                media.append({"type": "photo", "media": f"attach://{name}", "caption": caption})
                fh = open(path, "rb")
                handles.append(fh)
                files[name] = (os.path.basename(path), fh, "image/jpeg")
            res = self.call("sendMediaGroup", {"chat_id": self.chat_id, "media": json.dumps(media), **self._reply()},
                            files=files, timeout=300)
        finally:
            for fh in handles:
                fh.close()
        return bool(res.get("ok"))

    def send_video(self, path: str, caption: str, width: int, height: int, duration: int) -> bool:
        data = {"chat_id": self.chat_id, "caption": caption, "parse_mode": "HTML", "width": width,
                "height": height, "duration": duration, "supports_streaming": "true", **self._reply()}
        with open(path, "rb") as f:
            res = self.call("sendVideo", data, files={"video": (os.path.basename(path), f, "video/mp4")},
                            timeout=900)
        return bool(res.get("ok"))
