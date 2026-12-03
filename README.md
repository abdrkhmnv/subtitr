# Subtitr bot 🎬

Telegram bot: video yuborasiz → nutq taniladi → **8 ta subtitr dizayni o'z videongiz
ustida** ko'rsatiladi → tanlaganingiz bilan subtitr videoga yozib qaytariladi.

```
Siz ──video/havola──► Telegram bot (Telegram Serverless, telegram/)
                         │  til tugmalari
                         ▼
                 GitHub Actions — preview
                   yuklash → Whisper (nutq) → 8 ta namuna rasm + tugmalar
                   transkript keshga saqlanadi
                         │  dizayn tugmasi
                         ▼
                 GitHub Actions — render
                   transkript keshdan → ASS subtitr → ffmpeg/libass → video
```

## Dizaynlar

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

O'lcham va joylashuv tavsiyalar bo'yicha avtomatik: harf ~7% (kalta tomondan; 1080×1920 da ~76 px),
vertikal videoda pastki-o'rta qism (pastki UI tugmalaridan yuqorida), gorizontalda pastda.
Iboralar 1–9 so'zdan (dizaynga qarab), gap oxiri va pauzalarda bo'linadi.

Dizaynlar `subtitr/styles.py` da — rang, shrift, o'lcham, so'zlar soni bitta joyda.
Shriftlar `fonts/` papkasida (Montserrat, Anton — SIL Open Font License, `fonts/OFL-*.txt`).

## Cheklovlar

- Telegram orqali yuborilgan fayl **20 MB gacha** (bot API cheklovi). Kattasi uchun havola yuboring
  (YouTube, Instagram, TikTok va yt-dlp qo'llaydigan boshqa saytlar).
- Video **10 daqiqagacha**; tayyor video 50 MB dan oshsa 720p ga siqiladi.
- O'zbekcha uchun Whisper `medium` modeli ishlatiladi (aniqroq, lekin sekinroq).

## Sozlash (bir marta)

1. **@BotFather** → `/newbot` → yangi botda **Serverless**'ni yoqing.
2. Repo → **Settings → Secrets and variables → Actions**:
   - `TG_BOT_TOKEN` — botning API tokeni
   - `TGCLOUD_TOKEN` — Serverless → CLI Access token
   - `YT_COOKIES` *(ixtiyoriy)* — YouTube havolalari uchun (shorts repo'dagi bilan bir xil)
3. **Actions → Bot deploy → Run workflow** (keyin `telegram/` o'zgarsa o'zi deploy bo'ladi).
4. GitHub token: github.com/settings/personal-access-tokens → Shorts bot uchun yaratgan tokenni
   tahrirlab, **Repository access** ga `subtitr` ni ham qo'shing (Contents: Read and write) —
   yoki yangisini yarating. Botga: `/settoken github_pat_...`
5. Botga video yuboring.

Admin ID: `telegram/tgcloud/lib/config.js` → `ADMIN_IDS`. Boshqalarga ruxsat: `/adduser <id>`.

## Testlar

```bash
python tests/test_ass.py          # 8 dizayn ffmpeg/libass bilan chiziladi
cd telegram && npm test           # bot oqimi (SDK taqlidi bilan)
```
