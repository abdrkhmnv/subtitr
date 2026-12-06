// Database yordamchilari.
import { db } from 'sdk';
import { eq, and, gte, desc } from 'sdk/db';
import { settings, members, jobs, videos } from '../schema.js';
import { ADMIN_IDS, VIDEO_TTL_SECONDS } from './config.js';

export const now = () => Math.floor(Date.now() / 1000);

export async function getSetting(key) {
  const row = await db.select().from(settings).where(eq(settings.key, key)).get();
  return row?.value ?? null;
}

export async function setSetting(key, value) {
  await db.insert(settings).values({ key, value, updatedAt: now() })
    .onConflictDoUpdate({ target: settings.key, set: { value, updatedAt: now() } }).run();
}

// Foydalanuvchi tanlagan joylashuv — keyingi videolar uchun ham eslab qolinadi.
export async function getPos(userId) {
  const v = await getSetting(`pos:${Number(userId)}`);
  return ['auto', 'top', 'bottom'].includes(v) ? v : 'auto';
}

export async function setPos(userId, pos) {
  await setSetting(`pos:${Number(userId)}`, pos);
}

export const isAdmin = (id) => ADMIN_IDS.includes(Number(id));

export async function isAllowed(id) {
  if (isAdmin(id)) return true;
  return Boolean(await db.select().from(members).where(eq(members.telegramId, Number(id))).get());
}

export async function addMember(id, addedBy) {
  await db.insert(members).values({ telegramId: Number(id), addedBy: Number(addedBy) }).onConflictDoNothing().run();
}

export async function removeMember(id) {
  const r = await db.delete(members).where(eq(members.telegramId, Number(id))).run();
  return Number(r?.changes ?? 0) > 0;
}

export async function listMembers() {
  return db.select().from(members).orderBy(desc(members.createdAt)).limit(100).all();
}

export async function recordJob(userId, phase) {
  await db.insert(jobs).values({ userId: Number(userId), phase, createdAt: now() }).run();
}

export async function jobsSince(userId, sinceTs) {
  return db.$count(jobs, and(eq(jobs.userId, Number(userId)), gte(jobs.createdAt, sinceTs)));
}

export async function lastJob(userId) {
  return db.select().from(jobs).where(eq(jobs.userId, Number(userId))).orderBy(desc(jobs.createdAt)).limit(1).get();
}

function randomTag(n = 10) {
  const abc = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  let s = '';
  for (let i = 0; i < n; i++) s += abc[Math.floor(Math.random() * abc.length)];
  return s;
}

/** Yangi video: foydalanuvchining eski (tugallanmagan) videolari o'chiriladi. */
export async function createVideo(v) {
  await db.delete(videos).where(eq(videos.userId, Number(v.userId))).run();
  const r = await db.insert(videos).values({ ...v, key: 'tmp', stage: 'lang', createdAt: now() }).returning().run();
  const row = Array.isArray(r) ? r[0] : r;
  const key = `${row.id}-${randomTag()}`;
  await db.update(videos).set({ key }).where(eq(videos.id, row.id)).run();
  return { ...row, key };
}

export async function getVideo(id, userId) {
  const row = await db.select().from(videos).where(eq(videos.id, Number(id))).get();
  if (!row || row.userId !== Number(userId)) return null;
  if (now() - row.createdAt > VIDEO_TTL_SECONDS) return null;
  return row;
}

export async function updateVideo(id, fields) {
  await db.update(videos).set(fields).where(eq(videos.id, Number(id))).run();
}
