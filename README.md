<div align="center">

# 🎬 Subtitr bot

**Videongizga bir necha bosishda chiroyli, animatsiyali subtitr qo‘yadigan Telegram bot**

Video yuborasiz → nutq avtomatik taniladi → 9 ta dizaynni **o‘z videongiz ustida** ko‘rasiz → tanlaganingiz bilan tayyor video qaytadi.

![Telegram Bot](https://img.shields.io/badge/Telegram-Bot-26A5E4?logo=telegram&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Whisper](https://img.shields.io/badge/nutq-faster--whisper-412991)
![FFmpeg](https://img.shields.io/badge/render-FFmpeg%20%2B%20libass-007808?logo=ffmpeg&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/ishlov-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)

</div>

---

## ✨ Imkoniyatlar

- 🗣 **Nutqni tanish** — o‘zbek, rus, ingliz tillari yoki tilni avtomatik aniqlash (faster-whisper)
- 🎨 **9 ta dizayn** — Shorts/Reels uchun mo‘ljallangan, so‘zma-so‘z animatsiya bilan
- 👀 **Oldindan ko‘rish** — har bir dizayn namunasi sizning videongiz kadri ustida chiziladi
- 🔗 **Fayl yoki havola** — Telegram orqali video yoki YouTube / Instagram / TikTok havolasi
- 📐 **Avtomatik joylashuv** — vertikal va gorizontal video uchun o‘lcham va joy o‘zi tanlanadi
- ⚡ **Tez qayta render** — transkript keshda saqlanadi, boshqa dizaynni sinash nutqni qayta tanimaydi
- 🔒 **Kirish nazorati** — admin ruxsat beradi, kunlik limitlar bor

## ⚙️ Qanday ishlaydi

```
Siz ──video/havola──► Telegram bot (Telegram Serverless, telegram/)
                         │  til tugmalari
                         ▼
                 GitHub Actions — preview
                   yuklash → Whisper (nutq) → 9 ta namuna rasm + tugmalar
                   transkript keshga saqlanadi
                         │  dizayn tugmasi
                         ▼
                 GitHub Actions — render
                   transkript keshdan → ASS subtitr → ffmpeg/libass → video
```

Bot qismi yengil — u faqat xabarlarni qabul qiladi va topshiriqni `repository_dispatch` orqali GitHub Actions’ga yuboradi. Og‘ir ish (nutqni tanish, render) Actions serverida bajariladi, natija to‘g‘ridan-to‘g‘ri Telegram’ga qaytariladi.

| Qism | Texnologiya |
|---|---|
| Bot | Telegram Serverless (JavaScript) |
| Nutqni tanish | faster-whisper (`medium` — o‘zbekcha uchun) |
| Subtitr | ASS formati, `subtitr/ass.py` |
| Render | FFmpeg + libass |
| Video yuklash | yt-dlp |
| Ishlov serveri | GitHub Actions |

## 🎨 Dizaynlar

| # | Nomi | Tavsif |
|---|---|---|
| 1 | Qalin oq | Qalin oq + qora kontur, aytilayotgan so'z sariq — Shorts uchun eng xavfsiz |
| 2 | Quti | Yarim shaffof qora quti ichida — har qanday fonda o'qiladi |
| 3 | Biznes | Anton, katta harf, 2 so'zdan, kalit so'z yashil va kattaroq |
| 4 | Ko'ngilochar | Montserrat Black, katta harf, 1–2 so'z, sariq urg'u, "pop" chiqish |
| 5 | Karaoke | Butun ibora ko'rinadi, aytilgan so'z yonadi, qolgani xira |
| 6 | Pop | Aytilayotgan so'z binafsha fon ustida kattalashadi |
| 7 | Neon | Pushti nur sochuvchi kontur |
| 8 | Minimal | Kichik, nozik, pastroqda — podkast va intervyu uchun |
| 9 | Lirik | Qo'shiq matni uslubi: tepada, so'zlar xiralikdan birma-bir chiqadi, kalit so'zlar pastel rangda, qavsdagi qo'shimchalar kichik va xira, ibora xiralashib yo'qoladi |

O'lcham va joylashuv tavsiyalar bo'yicha avtomatik: harf ~7% (kalta tomondan; 1080×1920 da ~76 px),
vertikal videoda pastki-o'rta qism (pastki UI tugmalaridan yuqorida), gorizontalda pastda; «Lirik» — tepada.

**📍 Joylashuv.** Dizayn tugmalari ostida `Avto · ⬆️ Tepada · ⬇️ Pastda` qatori bor. *Avto* — dizaynning o'zi
qayerda bo'lsa (Lirik tepada, qolganlari pastda); *Tepada*/*Pastda* — barcha dizaynlarni majburan o'sha joyga qo'yadi.
Tanlov har bir foydalanuvchi uchun eslab qolinadi (keyingi videolarda ham amal qiladi) va limitga hisoblanmaydi.
Iboralar 1–9 so'zdan (dizaynga qarab), gap oxiri va pauzalarda bo'linadi.

Dizaynlar `subtitr/styles.py` da — rang, shrift, o'lcham, so'zlar soni bitta joyda.
Shriftlar `fonts/` papkasida (Montserrat, Anton, Inter Display — SIL Open Font License, `fonts/OFL-*.txt`).

## 📏 Cheklovlar

- Telegram orqali yuborilgan fayl **20 MB gacha** (bot API cheklovi). Kattasi uchun havola yuboring
  (YouTube, Instagram, TikTok va yt-dlp qo'llaydigan boshqa saytlar).
- Video **10 daqiqagacha**; tayyor video 50 MB dan oshsa 720p ga siqiladi.
- O'zbekcha uchun Whisper `medium` modeli ishlatiladi (aniqroq, lekin sekinroq).

## 🚀 Sozlash (bir marta)

1. **@BotFather** → `/newbot` → yangi botda **Serverless**'ni yoqing.
2. Repo → **Settings → Secrets and variables → Actions**:
   - `TG_BOT_TOKEN` — botning API tokeni
   - `TGCLOUD_TOKEN` — Serverless → CLI Access token
   - `YT_COOKIES` *(ixtiyoriy)* — YouTube "bot emasligingizni tasdiqlang" desa, brauzerdan eksport qilingan cookies
3. **Actions → Bot deploy → Run workflow** (keyin `telegram/` o'zgarsa o'zi deploy bo'ladi).
4. GitHub token: github.com/settings/personal-access-tokens → fine-grained token yarating,
   **Repository access** ga `subtitr` ni qo'shing (Contents: Read and write). Botga: `/settoken github_pat_...`
5. Botga video yuboring.

Admin ID: `telegram/tgcloud/lib/config.js` → `ADMIN_IDS`. Boshqalarga ruxsat: `/adduser <id>`, olib tashlash: `/deluser <id>`, ro‘yxat: `/users`.
Kunlik limit: a'zo uchun 20 ta, admin uchun 100 ta video.

## 🧪 Testlar

```bash
python tests/test_ass.py          # 9 dizayn ffmpeg/libass bilan chiziladi
cd telegram && npm test           # bot oqimi (SDK taqlidi bilan)
```

## 📜 Litsenziyalar

Shriftlar (Montserrat, Anton) — [SIL Open Font License](fonts/). 

---

<div align="center">

Muallif: <a href="https://github.com/abdrkhmnv">@abdrkhmnv</a>

</div>
