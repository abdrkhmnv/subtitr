import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';

const fetchCalls = [];
let fetchStatus = 204;
globalThis.fetch = async (url, opts) => {
  fetchCalls.push({ url, opts });
  return { status: fetchStatus, ok: fetchStatus >= 200 && fetchStatus < 300, text: async () => '' };
};

const sdk = await import('sdk');
const schema = await import('../tgcloud/schema.js');
const { default: onMessage, videoOf, urlOf } = await import('../tgcloud/handlers/message.js');
const { default: onCallback } = await import('../tgcloud/handlers/callback_query.js');

const ADMIN = 5375243478;
const USER = 5550001;
const TOKEN = 'github_pat_' + 'A'.repeat(70);
let msgId = 100;
let realNow = Date.now;
let clock = 0;

const msg = (from, extra) => ({ message_id: ++msgId, chat: { id: from, type: 'private' }, from: { id: from }, ...extra });
const text = (from, t) => msg(from, { text: t });
const vid = (from, size = 5e6, duration = 30) => msg(from, { video: { file_id: 'BAACAgIAAxkBAAIBfakeFILEid' + msgId, file_size: size, duration } });
const lastText = () => sdk.apiCalls.filter((c) => ['sendMessage', 'editMessageText'].includes(c.method)).at(-1)?.params.text ?? '';
function btn(prefix) {
  const c = [...sdk.apiCalls].reverse().find((x) => x.params?.reply_markup);
  return c?.params.reply_markup.inline_keyboard.flat().find((b) => b.callback_data.startsWith(prefix))?.callback_data;
}
async function press(from, data, messageId = 777) {
  await onCallback({ id: 'cb' + (++msgId), from: { id: from }, data, message: { message_id: messageId, chat: { id: from } } });
}
const payload = (i = -1) => JSON.parse(fetchCalls.at(i).opts.body).client_payload;
const tick = (sec) => { clock += sec * 1000; };

beforeEach(() => {
  sdk.__resetDatabase(schema);
  sdk.apiCalls.length = 0;
  fetchCalls.length = 0;
  fetchStatus = 204;
  clock = 0;
  Date.now = () => realNow() + clock;
});

test('video va havolani tanish', () => {
  assert.equal(videoOf({ video: { file_id: 'x'.repeat(20), file_size: 10, duration: 3 } }).size, 10);
  assert.ok(videoOf({ video_note: { file_id: 'x'.repeat(20) } }));
  assert.ok(videoOf({ document: { file_id: 'x'.repeat(20), mime_type: 'video/mp4' } }));
  assert.equal(videoOf({ document: { file_id: 'x'.repeat(20), mime_type: 'application/pdf' } }), null);
  assert.equal(urlOf('qara https://youtu.be/abc123 zo‘r'), 'https://youtu.be/abc123');
  assert.equal(urlOf('salom'), null);
});

test('to‘liq oqim: video → til → namunalar → 2 ta dizayn', async () => {
  await onMessage(text(ADMIN, `/settoken ${TOKEN}`));
  const v = vid(ADMIN);
  await onMessage(v);
  assert.match(lastText(), /qaysi tilda/);
  await press(ADMIN, btn('l:uz:'), 500);
  assert.equal(fetchCalls.length, 1);
  const p = payload();
  assert.equal(fetchCalls[0].url, 'https://api.github.com/repos/abdrkhmnv/subtitr/dispatches');
  assert.equal(JSON.parse(fetchCalls[0].opts.body).event_type, 'subtitr');
  assert.equal(p.phase, 'preview');
  assert.equal(p.src_kind, 'tg');
  assert.equal(p.src, v.video.file_id);
  assert.equal(p.lang, 'uz');
  assert.equal(p.status_id, 500);
  assert.equal(p.reply_to, v.message_id);
  assert.match(p.key, /^\d+-[A-Za-z0-9]{10}$/);
  assert.ok(Object.keys(p).length <= 10);
  assert.match(lastText(), /2–5 daqiqa/);

  const vidId = p.key.split('-')[0];
  await press(ADMIN, `l:ru:${vidId}`);            // til ikkinchi marta tanlanmaydi
  assert.equal(fetchCalls.length, 1);

  tick(15);
  await press(ADMIN, `d:5:${vidId}`);
  assert.equal(fetchCalls.length, 2);
  assert.deepEqual({ ph: payload().phase, st: payload().style, key: payload().key }, { ph: 'render', st: '5', key: p.key });
  assert.match(sdk.apiCalls.filter((c) => c.method === 'sendMessage').at(-1).params.text, /Karaoke/);

  await press(ADMIN, `d:6:${vidId}`);             // cooldown
  assert.equal(fetchCalls.length, 2);
  tick(15);
  await press(ADMIN, `d:6:${vidId}`);
  assert.equal(payload().style, '6');
});

test('joylashuv: tepada/pastda tanlanadi, eslab qolinadi, limitga tushmaydi', async () => {
  await onMessage(text(ADMIN, `/settoken ${TOKEN}`));
  await onMessage(vid(ADMIN));
  await press(ADMIN, btn('l:uz:'), 500);
  assert.equal(payload().pos, 'auto');
  const vidId = payload().key.split('-')[0];

  await press(ADMIN, `p:top:${vidId}`, 900);      // cooldown paytida ham ishlaydi
  assert.equal(fetchCalls.length, 1);
  const edit = sdk.apiCalls.filter((c) => c.method === 'editMessageReplyMarkup').at(-1);
  assert.equal(edit.params.message_id, 900);
  const rows = edit.params.reply_markup.inline_keyboard;
  assert.equal(rows.flat().filter((b) => b.callback_data.startsWith('d:')).length, 9);
  assert.deepEqual(rows.at(-1).map((b) => b.text), ['Avto', '✅ ⬆️ Tepada', '⬇️ Pastda']);

  tick(15);
  await press(ADMIN, `d:9:${vidId}`);
  assert.equal(payload().pos, 'top');
  assert.equal(payload().style, '9');
  assert.ok(Object.keys(payload()).length <= 10);
  assert.match(sdk.apiCalls.filter((c) => c.method === 'sendMessage').at(-1).params.text, /tepada/);

  await press(ADMIN, `p:bottom:${vidId}`);
  await onMessage(vid(ADMIN));                    // keyingi video ham shu joylashuvda
  tick(15);
  await press(ADMIN, btn('l:ru:'));
  assert.equal(payload().pos, 'bottom');

  await press(ADMIN, `p:middle:${vidId}`);       // noma'lum qiymat saqlanmaydi
  tick(15);
  await press(ADMIN, `d:1:${payload().key.split('-')[0]}`);
  assert.equal(payload().pos, 'bottom');
});

test('katta va uzun videolar rad etiladi', async () => {
  await onMessage(vid(ADMIN, 30 * 1048576));
  assert.match(lastText(), /20 MB/);
  await onMessage(vid(ADMIN, 1e6, 900));
  assert.match(lastText(), /15 daqiqa/);
  assert.equal(btn('l:'), undefined);
});

test('havola bilan ham ishlaydi; dizayn tilsiz bosilmaydi', async () => {
  await onMessage(text(ADMIN, `/settoken ${TOKEN}`));
  await onMessage(text(ADMIN, 'https://www.instagram.com/reel/ABC123/'));
  const l = btn('l:auto:');
  const id = l.split(':')[2];
  await press(ADMIN, `d:1:${id}`);
  assert.equal(fetchCalls.length, 0);
  await press(ADMIN, l);
  assert.equal(payload().src_kind, 'url');
  assert.equal(payload().src, 'https://www.instagram.com/reel/ABC123/');
  assert.equal(payload().lang, 'auto');
});

test('begona foydalanuvchi va begona tugma', async () => {
  await onMessage(vid(USER));
  assert.match(lastText(), /shaxsiy/);
  await onMessage(text(ADMIN, `/settoken ${TOKEN}`));
  await onMessage(vid(ADMIN));
  const l = btn('l:uz:');
  await onMessage(text(ADMIN, `/adduser ${USER}`));
  await press(USER, l);                          // boshqa odamning videosi
  assert.equal(fetchCalls.length, 0);
});

test('token yo‘q yoki GitHub xatosi — tushunarli xabar', async () => {
  await onMessage(vid(ADMIN));
  await press(ADMIN, btn('l:uz:'));
  assert.match(lastText(), /settoken/);
  await onMessage(text(ADMIN, `/settoken ${TOKEN}`));
  fetchStatus = 404;
  await onMessage(vid(ADMIN));
  await press(ADMIN, btn('l:en:'));
  assert.match(lastText(), /Repo topilmadi/);
  await onMessage(text(ADMIN, '/status'));
  assert.match(lastText(), /topshiriqlar: 0\//);
});

test('/settoken xabarni o‘chiradi; /id hammaga', async () => {
  await onMessage(text(ADMIN, `/settoken ${TOKEN}`));
  assert.ok(sdk.apiCalls.some((c) => c.method === 'deleteMessage'));
  await onMessage(text(USER, '/id'));
  assert.match(lastText(), new RegExp(String(USER)));
});
