// GET /api/plan/:code/versions  — the last saved versions (newest first), for "Restore earlier version"
import { db, wrap, json, bad } from "../../../../_lib/util.js";
import { byCode, codeParam } from "../../../../_lib/plans.js";
import { lookupGuard } from "../../../../_lib/guard.js";

export const onRequestGet = wrap(async ({ request, env, params }) => {
  const DB = await db(env);
  const g = await lookupGuard(DB, env, request);
  if (g.blocked) return bad("Too many tries. Wait an hour and try again.", 429);
  const code = codeParam(params.code);
  const row = code ? await byCode(DB, code) : null;
  if (!row) { await g.miss(); return bad("No plan with that code", 404); }
  const r = await DB.prepare(`SELECT id, saved_at, placed_count FROM plan_versions WHERE plan_id = ?1 ORDER BY id DESC LIMIT 30`).bind(row.id).all();
  return json({ versions: r.results.map(v => ({ id: v.id, savedAt: new Date(v.saved_at).toISOString(), placed: v.placed_count })) });
});
