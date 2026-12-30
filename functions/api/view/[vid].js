// GET /api/view/:vid  — the view-only copy of a plan (no code, no edit link)
import { db, wrap, json, bad } from "../../_lib/util.js";
import { byView } from "../../_lib/plans.js";
import { lookupGuard } from "../../_lib/guard.js";

export const onRequestGet = wrap(async ({ request, env, params }) => {
  const DB = await db(env);
  const g = await lookupGuard(DB, env, request);
  if (g.blocked) return bad("Too many tries. Wait an hour and try again.", 429);
  const vid = String(params.vid || "");
  const row = /^[A-Za-z0-9_-]{16,40}$/.test(vid) ? await byView(DB, vid) : null;
  if (!row) { await g.miss(); return bad("No plan at that link", 404); }
  let plan = null; try { plan = JSON.parse(row.body); } catch (e) {}
  if (plan) { delete plan.code; delete plan.view; }
  return json({ updatedAt: row.updated_at, plan });
});
