// GET /api/plan/:code  — open a plan by its code (anyone with the code can edit it)
import { db, wrap, json, bad } from "../../../_lib/util.js";
import { byCode, ownerView, codeParam } from "../../../_lib/plans.js";
import { lookupGuard } from "../../../_lib/guard.js";

export const onRequestGet = wrap(async ({ request, env, params }) => {
  const DB = await db(env);
  const g = await lookupGuard(DB, env, request);
  if (g.blocked) return bad("Too many tries. Wait an hour and try again.", 429);
  const code = codeParam(params.code);
  const row = code ? await byCode(DB, code) : null;
  if (!row) { await g.miss(); return bad("No plan with that code", 404); }
  await DB.prepare(`UPDATE plans SET touched_at = ?1 WHERE id = ?2`).bind(Date.now(), row.id).run();
  const n = await DB.prepare(`SELECT COUNT(*) AS n FROM plan_emails WHERE plan_id = ?1`).bind(row.id).first();
  return json({ ...ownerView(env, request, row), emails: n ? n.n : 0 });
});
