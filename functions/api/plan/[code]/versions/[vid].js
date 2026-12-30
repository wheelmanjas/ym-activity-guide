// GET /api/plan/:code/versions/:id  — one saved version's plan (the page then saves it as the newest version)
import { db, wrap, json, bad } from "../../../../_lib/util.js";
import { byCode, codeParam } from "../../../../_lib/plans.js";
import { lookupGuard } from "../../../../_lib/guard.js";

export const onRequestGet = wrap(async ({ request, env, params }) => {
  const DB = await db(env);
  const g = await lookupGuard(DB, env, request);
  if (g.blocked) return bad("Too many tries. Wait an hour and try again.", 429);
  const code = codeParam(params.code), vid = Number(params.vid);
  const row = code ? await byCode(DB, code) : null;
  if (!row) { await g.miss(); return bad("No plan with that code", 404); }
  if (!Number.isInteger(vid) || vid < 1) return bad("Bad version");
  const v = await DB.prepare(`SELECT saved_at, body FROM plan_versions WHERE plan_id = ?1 AND id = ?2`).bind(row.id, vid).first();
  if (!v) return bad("No such version", 404);
  let plan = null; try { plan = JSON.parse(v.body); } catch (e) {}
  return json({ savedAt: new Date(v.saved_at).toISOString(), plan });
});
