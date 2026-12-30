// POST /api/plan  — create a cloud plan (no code) or save one (with code)
// body: {code?, prev?, plan, track}
//   plan  = the full plan object (private: only the code holder gets it back)
//   track = {side, night, start, months, pool:[ids], placed:[[id, date]]}  (the only part the tracker reads)
//   prev  = the updatedAt this browser last synced; if the cloud copy changed since, 409 + the cloud copy
import { db, wrap, readJson, json, bad, cleanTrack, cleanPlan, cleanLabel, normCode, showCode, newCode, randomId, ipKey, hit, housekeeping, today, HttpError } from "../../_lib/util.js";
import { byCode, ownerView } from "../../_lib/plans.js";

const cfStr = v => (typeof v === "string" && v.length <= 80 ? v : null);
const VERSIONS_KEPT = 30; // one version per 10-minute stretch (env VERSION_GAP_SEC, used by tests)

function events(DB, oldT, newT) {
  const day = today(), stmts = [];
  const oldPool = new Set(oldT ? oldT.pool : []), oldPlaced = new Set(oldT ? oldT.placed.map(p => p[0]) : []);
  const add = (id, kind) => stmts.push(DB.prepare(`INSERT INTO events (day, activity_id, kind, n) VALUES (?1, ?2, ?3, 1) ON CONFLICT(day, activity_id, kind) DO UPDATE SET n = n + 1`).bind(day, id, kind));
  newT.pool.filter(id => !oldPool.has(id)).forEach(id => add(id, "pool"));
  [...new Set(newT.placed.map(p => p[0]))].filter(id => !oldPlaced.has(id)).forEach(id => add(id, "place"));
  return stmts;
}

async function versionStmts(DB, planId, body, placedCount, force, gapMs) {
  const now = Date.now();
  const last = await DB.prepare(`SELECT id, saved_at FROM plan_versions WHERE plan_id = ?1 ORDER BY id DESC LIMIT 1`).bind(planId).first();
  // autosave runs every few seconds while someone edits: keep one version per 10-minute stretch
  if (!force && last && now - last.saved_at < gapMs) return [DB.prepare(`UPDATE plan_versions SET body = ?1, placed_count = ?2 WHERE id = ?3`).bind(body, placedCount, last.id)];
  return [
    DB.prepare(`INSERT INTO plan_versions (plan_id, saved_at, placed_count, body) VALUES (?1, ?2, ?3, ?4)`).bind(planId, now, placedCount, body),
    DB.prepare(`DELETE FROM plan_versions WHERE plan_id = ?1 AND id NOT IN (SELECT id FROM plan_versions WHERE plan_id = ?1 ORDER BY id DESC LIMIT ${VERSIONS_KEPT})`).bind(planId),
  ];
}

export const onRequestPost = wrap(async ({ request, env, waitUntil }) => {
  const DB = await db(env);
  const ip = await ipKey(env, request);
  if (!(await hit(DB, "save:ip:" + ip, Number(env.SAVE_LIMIT || 1200), 3600))) return bad("Too many saves. Try again in a while.", 429);
  const b = await readJson(request);
  const track = cleanTrack(b.track);
  const plan = cleanPlan(b.plan);
  const label = cleanLabel(plan.ward);
  const now = Date.now();

  if (b.code == null || b.code === "") {
    if (!(await hit(DB, "create:ip:" + ip, Number(env.CREATE_LIMIT || 60), 3600))) return bad("Too many new plans. Try again in a while.", 429);
    const cf = request.cf || {};
    for (let i = 0; i < 6; i++) {
      const code = newCode(), id = randomId(16);
      plan.code = showCode(code);
      const body = JSON.stringify(plan);
      try {
        await DB.batch([
          DB.prepare(`INSERT INTO plans (id, code, edit_secret, view_id, side, night, start_month, months, placed, pool, city, region, country, created_at, updated_at, touched_at, label, body)
                      VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12, ?13, ?14, ?15, ?16, ?17, ?18)`)
            .bind(id, code, randomId(24), randomId(18), track.side, track.night, track.start, track.months, JSON.stringify(track.placed), JSON.stringify(track.pool),
                  cfStr(cf.city), cfStr(cf.region), cfStr(cf.country), new Date(now).toISOString(), plan.updatedAt, now, label, body),
          ...events(DB, null, track),
          DB.prepare(`INSERT INTO plan_versions (plan_id, saved_at, placed_count, body) VALUES (?1, ?2, ?3, ?4)`).bind(id, now, track.placed.length, body),
        ]);
      } catch (e) {
        if (/UNIQUE/i.test(String(e && e.message))) continue; // code (or id) already taken: draw again
        throw e;
      }
      await housekeeping(DB, { waitUntil });
      const row = await byCode(DB, code);
      return json({ created: true, ...ownerView(env, request, row) }, 201);
    }
    throw new HttpError(503, "Couldn't make a plan code. Try again.");
  }

  const code = normCode(b.code);
  if (!code) return bad("Bad code");
  const row = await byCode(DB, code);
  if (!row) return bad("No plan with that code", 404);
  if (typeof b.prev !== "string" || b.prev !== row.updated_at) return json({ conflict: true, ...ownerView(env, request, row) }, 409);
  plan.code = showCode(code);
  const body = JSON.stringify(plan);
  let oldT = null; try { oldT = { pool: JSON.parse(row.pool), placed: JSON.parse(row.placed) }; } catch (e) {}
  const res = await DB.prepare(`UPDATE plans SET side = ?1, night = ?2, start_month = ?3, months = ?4, placed = ?5, pool = ?6, updated_at = ?7, touched_at = ?8, label = ?9, body = ?10
                WHERE id = ?11 AND updated_at = ?12`)
      .bind(track.side, track.night, track.start, track.months, JSON.stringify(track.placed), JSON.stringify(track.pool), plan.updatedAt, now, label, body, row.id, row.updated_at).run();
  if (!res.meta.changes) { const fresh = await byCode(DB, code); return json({ conflict: true, ...ownerView(env, request, fresh) }, 409); }
  await DB.batch([...events(DB, oldT, track), ...(await versionStmts(DB, row.id, body, track.placed.length, b.restore === true, Number(env.VERSION_GAP_SEC || 600) * 1000))]);
  await housekeeping(DB, { waitUntil });
  return json({ saved: true, code: plan.code, updatedAt: plan.updatedAt });
});
