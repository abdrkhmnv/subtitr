// Bot sozlamalari. Tokenlar bu yerda SAQLANMAYDI (GitHub token — /settoken orqali database'da).

// Admin(lar)ning Telegram ID'si (/id buyrug'i bilan bilib olinadi)
export const ADMIN_IDS = [5375243478];

// Videoni ishlaydigan GitHub repo va hodisa nomi (.github/workflows/job.yml)
export const GITHUB_REPO = 'abdrkhmnv/subtitr';
export const DISPATCH_EVENT = 'subtitr';

// Telegram botlar foydalanuvchi faylini 20 MB gacha yuklab oladi
export const MAX_FILE_MB = 20;
export const MAX_DURATION_SEC = 10 * 60;

// Limitlar (namuna ham, tayyor video ham bitta topshiriq hisoblanadi)
export const JOBS_PER_DAY_MEMBER = 20;
export const JOBS_PER_DAY_ADMIN = 100;
export const COOLDOWN_SECONDS = 10;
export const VIDEO_TTL_SECONDS = 24 * 3600;   // shu vaqt ichida boshqa dizaynlarni ham tanlash mumkin

export const LANGS = {
  auto: '🌐 Tilni o‘zi aniqlasin',
  uz: '🇺🇿 O‘zbekcha',
  ru: '🇷🇺 Ruscha',
  en: '🇬🇧 Inglizcha',
};

// Subtitr joylashuvi. 'auto' — dizaynning o'zi qayerda bo'lsa (Lirik tepada, qolganlari pastda).
// subtitr/job.py dagi POSITIONS bilan bir xil bo'lishi kerak.
export const POSITIONS = {
  auto: 'Avto',
  top: '⬆️ Tepada',
  bottom: '⬇️ Pastda',
};

// subtitr/styles.py bilan bir xil tartibda
export const DESIGNS = ['Qalin oq', 'Quti', 'Biznes', 'Ko‘ngilochar', 'Karaoke', 'Pop', 'Neon', 'Minimal', 'Lirik'];
