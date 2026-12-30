import { SCHEMA } from "./schema.js";

/* ---------------------------------------------------------------- responses */
export const json = (obj, status = 200, extra = {}) =>
  new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff", ...extra } });
export const bad = (msg, status = 400) => json({ error: msg }, status);
export const notFound = () => new Response("Not found", { status: 404, headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" } });

/* ---------------------------------------------------------------- schema, created lazily once per isolate */
let ready = null;
export function db(env) {
  if (!env.DB) throw new Error("D1 binding DB is missing");
  if (!ready) ready = env.DB.batch(SCHEMA.map(s => env.DB.prepare(s))).catch(e => { ready = null; throw e; });
  return ready.then(() => env.DB);
}

/* ---------------------------------------------------------------- body: JSON, at most 64 KB */
export const MAX_BODY = 64 * 1024;
export async function readJson(request) {
  const len = Number(request.headers.get("content-length") || 0);
  if (len > MAX_BODY) throw new HttpError(413, "Too large");
  const ct = request.headers.get("content-type") || "";
  if (!/^application\/json\b/i.test(ct)) throw new HttpError(415, "Send JSON");
  const buf = await request.arrayBuffer();
  if (buf.byteLength > MAX_BODY) throw new HttpError(413, "Too large");
  try { return JSON.parse(new TextDecoder().decode(buf)); } catch (e) { throw new HttpError(400, "Bad JSON"); }
}
export class HttpError extends Error { constructor(status, msg) { super(msg); this.status = status; } }
export const wrap = fn => async ctx => {
  try { return await fn(ctx); }
  catch (e) {
    if (e instanceof HttpError) return bad(e.message, e.status);
    console.error("api error", e && e.stack || e);
    return bad("Something went wrong", 500);
  }
};

/* ---------------------------------------------------------------- hashing, random */
const enc = new TextEncoder();
const hex = buf => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("");
export const sha256 = async s => hex(await crypto.subtle.digest("SHA-256", enc.encode(s)));
export function pepper(env) {
  const p = env.EMAIL_PEPPER;
  if (!p || p.length < 16) throw new Error("EMAIL_PEPPER is not set (or shorter than 16 characters)");
  return p;
}
export const normEmail = e => String(e || "").trim().toLowerCase();
export const EMAIL_RE = /^[^\s@<>()\[\],;:"\\]{1,64}@[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$/;
export const validEmail = e => { const n = normEmail(e); return n.length <= 254 && EMAIL_RE.test(n) && /\.[a-z]{2,}$/.test(n); };
export const emailHash = async (env, e) => sha256(pepper(env) + ":email:" + normEmail(e));
// rate-limit key for the caller: a hash of the IP that changes every day; the IP itself is never stored
export async function ipKey(env, request) {
  const ip = request.headers.get("cf-connecting-ip") || request.headers.get("x-forwarded-for") || "local";
  return (await sha256(pepper(env) + ":ip:" + new Date().toISOString().slice(0, 10) + ":" + ip)).slice(0, 32);
}
export function randomId(bytes = 16) {
  const a = crypto.getRandomValues(new Uint8Array(bytes));
  return btoa(String.fromCharCode(...a)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
export async function hmac(env, msg) {
  const key = await crypto.subtle.importKey("raw", enc.encode(pepper(env)), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", key, enc.encode(msg));
  return btoa(String.fromCharCode(...new Uint8Array(sig))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "").slice(0, 32);
}
// constant-time string compare (for the tracker key and signed tokens)
export function safeEqual(a, b) {
  a = String(a == null ? "" : a); b = String(b == null ? "" : b);
  const ea = enc.encode(a), eb = enc.encode(b);
  let diff = ea.length ^ eb.length;
  for (let i = 0; i < Math.max(ea.length, eb.length); i++) diff |= (ea[i % (ea.length || 1)] || 0) ^ (eb[i % (eb.length || 1)] || 0);
  return diff === 0 && ea.length === eb.length;
}

/* ---------------------------------------------------------------- plan codes: WORD + 4 digits, no O/0/I/1 */
// friendly, unambiguous words with no letters I or O (so codes never mix up O/0 or I/1)
export const WORDS = ["TEAL", "BEAR", "CEDAR", "MAPLE", "SAGE", "FERN", "LAKE", "PEAK", "HAWK", "DEER", "ELK", "BLUE", "AMBER", "ASPEN", "BEACH", "BERRY", "CAMP", "CLAY", "CREEK", "DAWN", "DUNE", "EAGLE", "EMBER", "GLADE", "GREEN", "HAZEL", "JADE", "LARK", "LEAF", "MARSH", "MESA", "PALM", "PEARL", "PLUM", "RAVEN", "REED", "RUBY", "SAND", "STAR", "SWAN", "TREK", "WAVE", "WREN", "APPLE", "ARCH", "CANAL", "CRANE", "EARTH", "GARNET", "KAYAK", "LUNAR", "PANDA", "PEACH", "PECAN", "SUMMER", "WALNUT", "AZURE", "BRAVE", "CLEAR", "DELTA", "FLASH", "GRAPE", "HAPPY", "JUMP", "LUCKY", "NEST", "PAGE", "QUEST", "SHELL", "SUNNY", "TUNDRA", "VALLEY", "WHALE", "ZEST", "BLAZE", "CREST", "FABLE", "HUSKY", "MERRY", "PLANET", "SPRUCE", "TRAVEL", "AMBLE", "BAKER", "CHEER", "DUSTY", "FALLS", "GLEAM", "HUMBLE", "JAZZ", "KETTLE", "LEMUR", "MEADE", "PEBBLE", "RANGE", "SKATE", "TRUNK", "UPLAND", "VELVET", "WATER", "YUCCA", "BUCK", "CLAM", "DUCK", "HARE", "LYNX"];
const WORDSET = new Set(WORDS);
const DIG = "23456789";
export function newCode() {
  const r = crypto.getRandomValues(new Uint32Array(5));
  return WORDS[r[0] % WORDS.length] + [1, 2, 3, 4].map(i => DIG[r[i] % 8]).join("");
}
// "teal 4821", "Teal-4821", "TEAL4821" → "TEAL4821"; anything else → null
export function normCode(s) {
  const t = String(s || "").toUpperCase().replace(/[^A-Z0-9]/g, "");
  const m = /^([A-Z]{3,8})([2-9]{4})$/.exec(t);
  return m && WORDSET.has(m[1]) ? t : null;
}
export const showCode = c => c.replace(/^([A-Z]+)(\d+)$/, "$1-$2");

/* ---------------------------------------------------------------- validation */
export const ID_RE = /^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$/;
export const DATE_RE = /^20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/;
export const MONTH_RE = /^20\d\d-(0[1-9]|1[0-2])$/;
export const MAX_POOL = 400, MAX_PLACED = 400;
// the anonymous summary the tracker is allowed to see: activity ids and dates only
export function cleanTrack(t, plan) {
  if (!t || typeof t !== "object") throw new HttpError(400, "Missing track");
  const side = t.side === "yw" ? "yw" : t.side === "ym" ? "ym" : null;
  const night = Number(t.night), months = Number(t.months);
  if (!side) throw new HttpError(400, "Bad side");
  if (!Number.isInteger(night) || night < 0 || night > 6) throw new HttpError(400, "Bad night");
  if (!MONTH_RE.test(String(t.start))) throw new HttpError(400, "Bad start");
  if (!Number.isInteger(months) || months < 1 || months > 24) throw new HttpError(400, "Bad months");
  if (!Array.isArray(t.pool) || t.pool.length > MAX_POOL) throw new HttpError(400, "Bad pool");
  if (!Array.isArray(t.placed) || t.placed.length > MAX_PLACED) throw new HttpError(400, "Bad placed");
  const pool = [...new Set(t.pool.map(String))];
  if (!pool.every(x => ID_RE.test(x))) throw new HttpError(400, "Bad activity id");
  const placed = [];
  for (const p of t.placed) {
    if (!Array.isArray(p) || p.length !== 2 || !ID_RE.test(String(p[0])) || !DATE_RE.test(String(p[1]))) throw new HttpError(400, "Bad placed item");
    placed.push([String(p[0]), String(p[1])]);
  }
  return { side, night, start: String(t.start), months, pool, placed };
}
// the private plan body: must be a plain object, sizes already capped by MAX_BODY
export function cleanPlan(p) {
  if (!p || typeof p !== "object" || Array.isArray(p)) throw new HttpError(400, "Missing plan");
  if (typeof p.updatedAt !== "string" || isNaN(Date.parse(p.updatedAt))) throw new HttpError(400, "Bad updatedAt");
  if (p.slots && (typeof p.slots !== "object" || Object.keys(p.slots).length > 800)) throw new HttpError(400, "Bad slots");
  if (p.pool && (!Array.isArray(p.pool) || p.pool.length > MAX_POOL)) throw new HttpError(400, "Bad pool");
  const out = { ...p };
  delete out.sample; delete out.emails; // never store anything email-like in the body
  return out;
}
// ward label: one line, plain characters, 60 at most (used only in the owner's email subject)
export const cleanLabel = s => String(s || "").replace(/[\u0000-\u001f\u007f<>"`\\{}\[\]|^~]/g, " ").replace(/https?:\/\/\S*/gi, "").replace(/\s+/g, " ").trim().slice(0, 60);

/* ---------------------------------------------------------------- rate limits (D1 counters) */
// returns true when the call is allowed
export async function hit(DB, key, limit, windowSec) {
  const now = Date.now();
  const row = await DB.prepare(
    `INSERT INTO rl (k, n, exp) VALUES (?1, 1, ?2)
     ON CONFLICT(k) DO UPDATE SET n = CASE WHEN rl.exp < ?3 THEN 1 ELSE rl.n + 1 END,
                                  exp = CASE WHEN rl.exp < ?3 THEN ?2 ELSE rl.exp END
     RETURNING n`).bind(key, now + windowSec * 1000, now).first();
  return !row || row.n <= limit;
}

/* ---------------------------------------------------------------- housekeeping, at most once an hour per isolate */
let lastClean = 0;
export async function housekeeping(DB, ctx) {
  const now = Date.now();
  if (now - lastClean < 3600e3) return;
  lastClean = now;
  const twoYears = now - 730 * 864e5;
  const work = DB.batch([
    // emails on plans nobody has saved or opened for two years are deleted
    DB.prepare(`DELETE FROM plan_emails WHERE plan_id IN (SELECT id FROM plans WHERE touched_at < ?1)`).bind(twoYears),
    DB.prepare(`DELETE FROM rl WHERE exp < ?1`).bind(now),
  ]).catch(e => console.error("housekeeping", e));
  if (ctx && ctx.waitUntil) ctx.waitUntil(work); else await work;
}

export const siteUrl = (env, request) => (env.SITE_URL || new URL(request.url).origin).replace(/\/+$/, "");
export const nowIso = () => new Date().toISOString();
export const today = () => new Date().toISOString().slice(0, 10);
