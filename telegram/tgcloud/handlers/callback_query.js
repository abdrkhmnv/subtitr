// Tugmalar:
//   "l:<auto|uz|ru|en>:<video_id>" — til → namunalar tayyorlanadi
//   "d:<1..8>:<video_id>"         — dizayn → tayyor video
import { api } from 'sdk';
import { isAllowed, getVideo, updateVideo } from '../lib/store.js';
import { startJob, editText, send, limitReason } from '../lib/jobs.js';
import { LANGS, DESIGNS } from '../lib/config.js';

async function answer(id, text, alert = false) {
  try { await api.answerCallbackQuery({ callback_query_id: id, text, show_alert: alert }); } catch { /* */ }
}

export default async function (query) {
  const m = /^([ld]):([a-z0-9]+):(\d+)$/.exec(String(query?.data ?? ''));
  if (!m) return answer(query.id, 'Noma’lum amal');
  const [, kind, value, id] = m;

  const userId = query.from?.id;   // foydalanuvchi faqat update.from orqali aniqlanadi
  if (!userId || !(await isAllowed(userId))) return answer(query.id, 'Ruxsat yo‘q', true);
  const msg = query.message;

  const video = await getVideo(id, userId);
  if (!video) {
    await answer(query.id, 'Bu video eskirgan — qaytadan yuboring', true);
    return;
  }

  const busy = await limitReason(userId);
  if (busy) return answer(query.id, busy.replace(/<[^>]+>/g, ''), true);

  if (kind === 'l') {
    if (!(value in LANGS)) return answer(query.id, 'Noma’lum til');
    if (video.stage !== 'lang') return answer(query.id, 'Til allaqachon tanlangan');
    await answer(query.id);
    await updateVideo(video.id, { lang: value, stage: 'design' });
    const statusId = msg?.message_id ?? 0;
    await editText(video.chatId, statusId,
      `⏳ Qabul qilindi (${LANGS[value].replace(/^\S+\s/, '')}). Nutq tanilib, ${DESIGNS.length} ta dizayn namunasi ` +
      'tayyorlanmoqda — odatda 2–5 daqiqa…');
    await startJob({ ...video, lang: value }, 'preview', 0, statusId);
    return;
  }

  // d: dizayn
  const n = Number(value);
  if (!(n >= 1 && n <= DESIGNS.length)) return answer(query.id, 'Noma’lum dizayn');
  if (video.stage !== 'design') return answer(query.id, 'Avval tilni tanlang', true);
  await answer(query.id, `${DESIGNS[n - 1]} — boshladik ✅`);
  const status = await send(video.chatId, `⏳ «${DESIGNS[n - 1]}» dizayni bilan subtitr yozilmoqda…`, {
    reply_parameters: { message_id: video.replyTo, allow_sending_without_reply: true },
  });
  await startJob(video, 'render', n, status?.message_id ?? 0);
}
