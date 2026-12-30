// POST /api/recover {email}  — "Forgot your code?" Emails every plan tied to that address, to that address.
// The answer is the same whether or not the email matched anything.
import { db, wrap, readJson, json, bad, validEmail, normEmail, emailHash, ipKey, hit } from "../_lib/util.js";
import { linkInfo } from "../_lib/plans.js";
import { sendEmail, recoveryEmail } from "../_lib/email.js";

export const SAME = "If that email is on any plans, we just sent the links. Check your spam folder too.";

export const onRequestPost = wrap(async ({ request, env }) => {
  const DB = await db(env);
  const b = await readJson(request);
  const e = normEmail(b.email);
  if (!validEmail(e)) return bad("Check the email address.");
  const h = await emailHash(env, e), ip = await ipKey(env, request);
  if (!(await hit(DB, "rec:ip:" + ip, Number(env.RECOVER_IP_LIMIT || 20), 3600))) return bad("Too many tries. Wait an hour and try again.", 429);
  if (!(await hit(DB, "rec:e:" + h, Number(env.RECOVER_EMAIL_LIMIT || 3), 3600))) return bad("Too many tries for that email. Wait an hour and try again.", 429);
  const r = await DB.prepare(`SELECT p.id, p.code, p.view_id, p.side, p.start_month, p.label FROM plan_emails e JOIN plans p ON p.id = e.plan_id
                              WHERE e.email_hash = ?1 ORDER BY p.updated_at DESC LIMIT 25`).bind(h).all();
  if (r.results.length) {
    const plans = [];
    for (const row of r.results) plans.push(await linkInfo(env, request, row, h));
    const m = recoveryEmail(plans);
    const s = await sendEmail(env, DB, { to: e, ...m });
    if (!s.ok) console.error("recovery email not sent", s.reason);
  }
  return json({ ok: true, message: SAME });
});
