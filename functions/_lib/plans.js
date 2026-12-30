import { normCode, showCode, siteUrl, hmac } from "./util.js";

export const COLS = "id, code, view_id, side, night, start_month, months, placed, pool, created_at, updated_at, label, body";
export const byCode = (DB, code) => DB.prepare(`SELECT ${COLS} FROM plans WHERE code = ?1`).bind(code).first();
export const byView = (DB, vid) => DB.prepare(`SELECT ${COLS} FROM plans WHERE view_id = ?1`).bind(vid).first();

// what the owner's browser gets back: the private body plus the links
export function ownerView(env, request, row) {
  const base = siteUrl(env, request), c = showCode(row.code);
  let plan = null; try { plan = JSON.parse(row.body); } catch (e) {}
  if (plan) plan.code = c;
  return { code: c, updatedAt: row.updated_at, editUrl: `${base}/p/${c}`, viewUrl: `${base}/v/${row.view_id}`, plan };
}

export async function removeUrl(env, request, planId, emailHash) {
  const t = await hmac(env, "unsub:" + planId + ":" + emailHash);
  return `${siteUrl(env, request)}/api/unsubscribe?p=${encodeURIComponent(planId)}&h=${encodeURIComponent(emailHash)}&t=${encodeURIComponent(t)}`;
}
export async function linkInfo(env, request, row, emailHash) {
  const base = siteUrl(env, request), c = showCode(row.code);
  return { label: row.label || "", side: row.side, start: row.start_month, code: c, editUrl: `${base}/p/${c}`, viewUrl: `${base}/v/${row.view_id}`, removeUrl: await removeUrl(env, request, row.id, emailHash) };
}
export const codeParam = p => normCode(decodeURIComponent(String(p || "")));
