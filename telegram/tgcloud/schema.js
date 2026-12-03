// Subtitr bot — database sxemasi (tgcloud SDK, SQLite). Foreign key ishlatilmaydi.
import { table, integer, text, index, sql } from 'sdk/db';

// Kalit–qiymat sozlamalar (GitHub token shu yerda — kodda emas).
export const settings = table('settings', {
  key:       text('key').primaryKey(),
  value:     text('value').notNull(),
  updatedAt: integer('updated_at').notNull().default(sql`(unixepoch())`),
});

// Admin ruxsat bergan foydalanuvchilar.
export const members = table('members', {
  telegramId: integer('telegram_id').primaryKey(),
  addedBy:    integer('added_by').notNull(),
  createdAt:  integer('created_at').notNull().default(sql`(unixepoch())`),
});

// GitHub'ga yuborilgan topshiriqlar — limit va /status uchun.
export const jobs = table('jobs', {
  id:        integer('id').primaryKey({ autoIncrement: true }),
  userId:    integer('user_id').notNull(),
  phase:     text('phase').notNull(),      // 'preview' | 'render'
  createdAt: integer('created_at').notNull().default(sql`(unixepoch())`),
}, (t) => ({
  userTimeIdx: index('idx_jobs_user_time').on(t.userId, t.createdAt),
}));

// Ishlanayotgan videolar: til → namunalar → dizayn(lar).
export const videos = table('videos', {
  id:        integer('id').primaryKey({ autoIncrement: true }),
  key:       text('key').notNull(),         // "<id>-<tasodifiy>" — transkript keshi kaliti
  userId:    integer('user_id').notNull(),
  chatId:    integer('chat_id').notNull(),
  srcKind:   text('src_kind').notNull(),    // 'tg' | 'url'
  src:       text('src').notNull(),         // file_id yoki havola
  lang:      text('lang'),
  stage:     text('stage').notNull(),       // 'lang' | 'design'
  replyTo:   integer('reply_to').notNull(),
  createdAt: integer('created_at').notNull().default(sql`(unixepoch())`),
}, (t) => ({
  userIdx: index('idx_videos_user').on(t.userId),
}));
