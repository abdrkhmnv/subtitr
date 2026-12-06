// Dizayn tugmalari + joylashuv qatori. subtitr/job.py dagi design_keyboard() bilan bir xil ko'rinishda.
import { DESIGNS, POSITIONS } from './config.js';

export function designKeyboard(videoId, pos = 'auto') {
  const rows = [];
  DESIGNS.forEach((name, i) => {
    const b = { text: `${i + 1} · ${name}`, callback_data: `d:${i + 1}:${videoId}` };
    if (i % 2 === 0) rows.push([b]); else rows.at(-1).push(b);
  });
  rows.push(Object.entries(POSITIONS).map(([key, label]) => ({
    text: (key === pos ? '✅ ' : '') + label,
    callback_data: `p:${key}:${videoId}`,
  })));
  return rows;
}
