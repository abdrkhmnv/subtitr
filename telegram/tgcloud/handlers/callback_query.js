// Tugmalar:
//   "l:<auto|uz|ru|en>:<video_id>" — til → namunalar tayyorlanadi
//   "d:<1..9>:<video_id>"         — dizayn → tayyor video
//   "p:<auto|top|bottom>:<video_id>" — subtitr joylashuvi (eslab qolinadi, topshiriq yuborilmaydi)
import { api } from 'sdk';
import { isAllowed, getVideo, updateVideo, getPos, setPos } from '../lib/store.js';
import { startJob, editText, send, limitReason } from '../lib/jobs.js';
import { LANGS, DESIGNS, POSITIONS } from '../lib/config.js';
import { designKeyboard } from '../lib/keyboard.js';

async function answer(id, text, alert = false) {
  try { await api.answerCallbackQuery({ callback_query_id: id, text, show_alert: alert }); } catch { /* */ }
}

export default async function (query) {
  const m = /^([ldp]):([a-z0-9]+):(\d+)$/.exec(String(query?.data ?? ''));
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

  // joylashuv — limitga tushmaydi, faqat tanlov saqlanadi va tugmalar yangilanadi
  if (kind === 'p') {
    if (!(value in POSITIONS)) return answer(query.id, 'Noma’lum joylashuv');
    await setPos(userId, value);
    await answer(query.id, value === 'auto' ? 'Joylashuv: dizaynga qarab' : `Subtitr ${POSITIONS[value].replace(/^\S+\s/, '').toLowerCase()} bo‘ladi`);
    if (msg?.message_id) {
      try {
        await api.editMessageReplyMarkup({
          chat_id: video.chatId, message_id: msg.message_id,
          reply_markup: { inline_keyboard: designKeyboard(video.id, value) },
        });
      } catch { /* "message is not modified" */ }
    }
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
  const pos = await getPos(userId);
  const where = pos === 'auto' ? '' : ` (${POSITIONS[pos].replace(/^\S+\s/, '').toLowerCase()})`;
  const status = await send(video.chatId, `⏳ «${DESIGNS[n - 1]}» dizayni bilan subtitr yozilmoqda${where}…`, {
    reply_parameters: { message_id: video.replyTo, allow_sending_without_reply: true },
  });
  await startJob(video, 'render', n, status?.message_id ?? 0);
}
