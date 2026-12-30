// POST /api/plan/:code/emails  {emails:[...], adult:true}
// Adds leaders' emails to a plan (stored only as peppered SHA-256 hashes) and emails each one the plan link right away.
import { db, wrap, readJson, json, bad, validEmail, normEmail, emailHash, ipKey, hit } from "../../../_lib/util.js";
import { byCode, codeParam, linkInfo } from "../../../_lib/plans.js";
import { lookupGuard } from "../../../_lib/guard.js";
import { sendEmail, planLinkEmail } from "../../../_lib/email.js";

const MAX_PER_REQUEST = 5, MAX_PER_PLAN = 12;

export const onRequestPost = wrap(async ({ request, env, params }) => {
  const DB = await db(env);
  const g = await lookupGuard(DB, env, request);
  if (g.blocked) return bad("Too many tries. Wait an hour and try again.", 429);
  const b = await readJson(request);
  if (b.adult !== true) return bad("Please confirm you're 18 or older.");
  if (!Array.isArray(b.emails) || !b.emails.length || b.emails.length > MAX_PER_REQUEST) return bad(`Add 1 to ${MAX_PER_REQUEST} emails at a time.`);
  const list = [...new Set(b.emails.map(normEmail))];
  const badOnes = list.filter(e => !validEmail(e));
  if (badOnes.length) return json({ error: "Check the email address" + (badOnes.length > 1 ? "es" : "") + ".", invalid: badOnes }, 400);
  const code = codeParam(params.code);
  const row = code ? await byCode(DB, code) : null;
  if (!row) { await g.miss(); return bad("No plan with that code", 404); }
  const have = await DB.prepare(`SELECT COUNT(*) AS n FROM plan_emails WHERE plan_id = ?1`).bind(row.id).first();
  if ((have ? have.n : 0) + list.length > MAX_PER_PLAN) return bad(`A plan can have up to ${MAX_PER_PLAN} emails. Remove one first.`);
  const ip = await ipKey(env, request);
  let sent = 0, capped = false, failed = 0;
  for (const e of list) {
    const h = await emailHash(env, e);
    await DB.prepare(`INSERT OR IGNORE INTO plan_emails (plan_id, email_hash, added_at) VALUES (?1, ?2, ?3)`).bind(row.id, h, Date.now()).run();
    // a stranger's inbox can't be flooded: at most 5 plan emails per address a day and 20 per caller an hour
    if (!(await hit(DB, "send:e:" + h, 5, 86400)) || !(await hit(DB, "send:ip:" + ip, 20, 3600))) { failed++; continue; }
    const m = planLinkEmail(await linkInfo(env, request, row, h));
    const r = await sendEmail(env, DB, { to: e, ...m });
    if (r.ok) sent++; else { failed++; if (r.reason === "cap") capped = true; }
  }
  const n = await DB.prepare(`SELECT COUNT(*) AS n FROM plan_emails WHERE plan_id = ?1`).bind(row.id).first();
  return json({ added: list.length, sent, failed, capped, emails: n ? n.n : 0 });
});
