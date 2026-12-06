// GitHub Actions'ga topshiriq yuborish + limitlar.
import { api } from 'sdk';
import { dispatchJob } from './github.js';
import { getSetting, getPos, recordJob, jobsSince, lastJob, isAdmin, now } from './store.js';
import { JOBS_PER_DAY_ADMIN, JOBS_PER_DAY_MEMBER, COOLDOWN_SECONDS } from './config.js';

export const TOKEN_KEY = 'github_token';

export async function send(chatId, text, extra = {}) {
  return api.sendMessage({
    chat_id: chatId, text, parse_mode: 'HTML', link_preview_options: { is_disabled: true }, ...extra,
  });
}

export async function editText(chatId, messageId, text, extra = {}) {
  try {
    await api.editMessageText({ chat_id: chatId, message_id: messageId, text, parse_mode: 'HTML', ...extra });
    return true;
  } catch (err) {
    console.log('edit failed', err?.code ?? 'unknown');
    return false;
  }
}

export function startOfDayTashkent(ts) {
  const offset = 5 * 3600;
  return Math.floor((ts + offset) / 86400) * 86400 - offset;
}

/** Limit tekshiruvi: null — mumkin, aks holda foydalanuvchiga ko'rsatiladigan sabab. */
export async function limitReason(userId) {
  const ts = now();
  const last = await lastJob(userId);
  if (last && ts - last.createdAt < COOLDOWN_SECONDS) {
    return `⏳ Biroz kuting — ${COOLDOWN_SECONDS - (ts - last.createdAt)} soniyadan keyin.`;
  }
  const limit = isAdmin(userId) ? JOBS_PER_DAY_ADMIN : JOBS_PER_DAY_MEMBER;
  if ((await jobsSince(userId, startOfDayTashkent(ts))) >= limit) {
    return `🚫 Bugungi limit tugadi (${limit} ta). Ertaga yana urinib ko‘ring.`;
  }
  return null;
}

/**
 * @param video videos qatori
 * @param phase 'preview' | 'render'
 * @param style 1..9 (render uchun)
 * @param statusId tahrirlanadigan holat xabari
 */
export async function startJob(video, phase, style, statusId) {
  const token = await getSetting(TOKEN_KEY);
  if (!token) {
    await editText(video.chatId, statusId, '⚙️ Bot hali sozlanmagan — admin /settoken bilan GitHub tokenini kiritsin.');
    return false;
  }
  let result;
  try {
    result = await dispatchJob(token, {
      phase,
      key: video.key,
      src_kind: video.srcKind,
      src: video.src,
      lang: video.lang || 'auto',
      style: String(style || 1),
      pos: await getPos(video.userId),    // client_payload'da ko'pi bilan 10 ta maydon bo'lishi mumkin — bu 10-chisi
      chat_id: video.chatId,
      status_id: statusId,
      reply_to: video.replyTo,
    });
  } catch (err) {
    console.log('dispatch error', err?.code ?? 'network');
    result = { ok: false, status: 0 };
  }
  if (!result.ok) {
    const why = {
      401: 'GitHub token yaroqsiz yoki muddati o‘tgan — admin /settoken bilan yangilasin.',
      403: 'GitHub tokenida ruxsat yetarli emas (Contents: Read and write kerak).',
      404: 'Repo topilmadi yoki token bu repoga ruxsat bermaydi.',
    }[result.status] ?? `GitHub bilan bog‘lanib bo‘lmadi (kod ${result.status}). Keyinroq urinib ko‘ring.`;
    await editText(video.chatId, statusId, '❌ ' + why);
    return false;
  }
  await recordJob(video.userId, phase);
  return true;
}
