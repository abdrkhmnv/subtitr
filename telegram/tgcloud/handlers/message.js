// Subtitr bot: video yoki havola qabul qiladi, tilni so'raydi.
import { api } from 'sdk';
import { looksLikeGithubToken } from '../lib/github.js';
import {
  now, setSetting, getSetting, isAdmin, isAllowed, addMember, removeMember, listMembers, jobsSince, createVideo,
} from '../lib/store.js';
import { TOKEN_KEY, send, startOfDayTashkent } from '../lib/jobs.js';
import {
  LANGS, MAX_FILE_MB, MAX_DURATION_SEC, JOBS_PER_DAY_ADMIN, JOBS_PER_DAY_MEMBER, DESIGNS,
} from '../lib/config.js';

const HELP =
  '🎬 <b>Subtitr bot</b>\n\n' +
  'Video yuboring — nutqni tanib, videoga chiroyli subtitr qo‘yib beraman.\n\n' +
  '1️⃣ Video yuborasiz (yoki YouTube / Instagram / TikTok havolasi)\n' +
  '2️⃣ Tilni tanlaysiz\n' +
  `3️⃣ ${DESIGNS.length} ta dizayn namunasini <b>o‘z videongiz ustida</b> ko‘rasiz\n` +
  '4️⃣ Yoqqanini bosasiz — tayyor video keladi. Boshqasini ham sinash mumkin.\n' +
  '📍 Subtitrni tepaga yoki pastga qo‘yish — dizayn tugmalari ostida.\n\n' +
  `📏 Fayl ${MAX_FILE_MB} MB gacha, video ${MAX_DURATION_SEC / 60} daqiqagacha. ` +
  'Kattaroq bo‘lsa — havola yuboring.\n\n' +
  'Buyruqlar: /status /id /help';

const ADMIN_HELP =
  '\n\n🔐 <b>Admin:</b>\n' +
  '/settoken &lt;github_token&gt; — GitHub tokenini saqlash\n' +
  '/adduser &lt;id&gt; · /deluser &lt;id&gt; · /users';

function parseCommand(text) {
  const m = /^\/([a-zA-Z_]+)(?:@\w+)?(?:\s+(.+))?$/s.exec(String(text ?? '').trim());
  return m ? { name: m[1].toLowerCase(), arg: (m[2] ?? '').trim() } : null;
}

/** Xabardagi video fayli: video, dumaloq video, GIF/animatsiya yoki video-hujjat. */
export function videoOf(message) {
  const v = message.video || message.video_note || message.animation ||
    (message.document && String(message.document.mime_type || '').startsWith('video/') ? message.document : null);
  if (!v?.file_id) return null;
  return { fileId: v.file_id, size: Number(v.file_size || 0), duration: Number(v.duration || 0) };
}

export function urlOf(text) {
  const m = /https?:\/\/[^\s<>"']{4,500}/i.exec(String(text ?? ''));
  return m ? m[0] : null;
}

async function askLanguage(chatId, video, replyTo) {
  const rows = Object.entries(LANGS).map(([k, label]) => [{ text: label, callback_data: `l:${k}:${video.id}` }]);
  await send(chatId, '🗣 <b>Videodagi nutq qaysi tilda?</b>', {
    reply_markup: { inline_keyboard: rows },
    reply_parameters: { message_id: replyTo, allow_sending_without_reply: true },
  });
}

async function admin(cmd, message) {
  const chatId = message.chat.id;
  if (cmd.name === 'settoken') {
    try { await api.deleteMessage({ chat_id: chatId, message_id: message.message_id }); } catch { /* */ }
    if (!looksLikeGithubToken(cmd.arg)) {
      await send(chatId, '❌ Token formati noto‘g‘ri (<code>github_pat_…</code> yoki <code>ghp_…</code>).');
      return true;
    }
    await setSetting(TOKEN_KEY, cmd.arg);
    await send(chatId, '✅ GitHub token saqlandi (xabaringiz xavfsizlik uchun o‘chirildi).');
    return true;
  }
  if (cmd.name === 'adduser' || cmd.name === 'deluser') {
    const id = /^\d{3,15}$/.test(cmd.arg) ? Number(cmd.arg) : null;
    if (!id) {
      await send(chatId, `Foydalanish: <code>/${cmd.name} 123456789</code>`);
      return true;
    }
    if (cmd.name === 'adduser') {
      await addMember(id, message.from.id);
      await send(chatId, `✅ <code>${id}</code> ga ruxsat berildi.`);
    } else {
      await send(chatId, (await removeMember(id)) ? `🗑 <code>${id}</code> o‘chirildi.` : 'Bunday foydalanuvchi yo‘q.');
    }
    return true;
  }
  if (cmd.name === 'users') {
    const rows = await listMembers();
    await send(chatId, rows.length
      ? '👥 Ruxsat berilganlar:\n' + rows.map((r) => `• <code>${r.telegramId}</code>`).join('\n')
      : 'Hozircha faqat admin foydalanadi. Qo‘shish: /adduser &lt;id&gt;');
    return true;
  }
  return false;
}

export default async function (message) {
  const chat = message?.chat;
  const from = message?.from;
  if (!chat || chat.type !== 'private' || !from) return;
  const chatId = chat.id;
  const text = message.text ?? message.caption ?? '';
  const cmd = parseCommand(message.text);

  if (cmd?.name === 'id') {
    await send(chatId, `🆔 Sizning Telegram ID: <code>${from.id}</code>`);
    return;
  }
  if (!(await isAllowed(from.id))) {
    await send(chatId, `⛔ Bu bot shaxsiy.\nSizning ID: <code>${from.id}</code> — admin sizni qo‘shishi kerak.`);
    return;
  }

  if (cmd) {
    if (cmd.name === 'start' || cmd.name === 'help') {
      await send(chatId, HELP + (isAdmin(from.id) ? ADMIN_HELP : ''));
      return;
    }
    if (cmd.name === 'status') {
      const limit = isAdmin(from.id) ? JOBS_PER_DAY_ADMIN : JOBS_PER_DAY_MEMBER;
      const today = await jobsSince(from.id, startOfDayTashkent(now()));
      await send(chatId, '📊 <b>Holat</b>\n' +
        `GitHub token: ${(await getSetting(TOKEN_KEY)) ? '✅ bor' : '❌ yo‘q'}\n` +
        `Bugungi topshiriqlar: ${today}/${limit}`);
      return;
    }
    if (isAdmin(from.id) && (await admin(cmd, message))) return;
    await send(chatId, 'Bunday buyruq yo‘q. /help');
    return;
  }

  const file = videoOf(message);
  if (file) {
    if (file.size > MAX_FILE_MB * 1024 * 1024) {
      await send(chatId,
        `📦 Fayl ${(file.size / 1048576).toFixed(1)} MB — Telegram botlarga ${MAX_FILE_MB} MB dan kattasini bermaydi.\n\n` +
        'Yo‘llar: videoni siqib qayta yuboring (masalan 720p) yoki YouTube / Instagram / TikTok havolasini yuboring.');
      return;
    }
    if (file.duration > MAX_DURATION_SEC) {
      await send(chatId, `⏱ Video ${Math.round(file.duration / 60)} daqiqa — ko‘pi bilan ${MAX_DURATION_SEC / 60} daqiqa bo‘lsin.`);
      return;
    }
    const video = await createVideo({
      userId: from.id, chatId, srcKind: 'tg', src: file.fileId, replyTo: message.message_id,
    });
    await askLanguage(chatId, video, message.message_id);
    return;
  }

  const url = urlOf(text);
  if (url) {
    const video = await createVideo({ userId: from.id, chatId, srcKind: 'url', src: url, replyTo: message.message_id });
    await askLanguage(chatId, video, message.message_id);
    return;
  }

  await send(chatId, '🎬 Video yoki video havolasini yuboring. Batafsil: /help');
}
