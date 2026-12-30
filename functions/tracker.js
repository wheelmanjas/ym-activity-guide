// /tracker?key=...  — Jason's private, anonymous view of what's being planned.
// Shows only: side, rough area, activity ids/names and dates. Never ward names, notes, emails or codes.
import { db, safeEqual, notFound } from "./_lib/util.js";

const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const SIDE = { ym: "Young Men", yw: "Young Women" };
let NAMES = null;
async function names(env, request) {
  if (NAMES) return NAMES;
  try {
    const r = await env.ASSETS.fetch(new URL("/data/names.json", request.url));
    if (r.ok) NAMES = await r.json();
  } catch (e) {}
  return NAMES || {};
}

export async function onRequestGet({ request, env }) {
  const key = new URL(request.url).searchParams.get("key");
  if (!env.TRACKER_KEY || env.TRACKER_KEY.length < 16 || !key || !safeEqual(key, env.TRACKER_KEY)) return notFound();
  const DB = await db(env);
  const N = await names(env, request);
  const nm = id => (N[id] && N[id].n) || id;
  const rows = (await DB.prepare(`SELECT side, city, region, country, start_month, months, placed, pool, created_at, updated_at FROM plans ORDER BY updated_at DESC LIMIT 5000`).all()).results;
  const plans = rows.map(r => { let placed = [], pool = []; try { placed = JSON.parse(r.placed); pool = JSON.parse(r.pool); } catch (e) {} return { ...r, placed, pool }; });
  const since30 = new Date(Date.now() - 30 * 864e5).toISOString();
  const active = plans.filter(p => p.updated_at >= since30).length;
  const bySide = { ym: 0, yw: 0 }; plans.forEach(p => bySide[p.side] = (bySide[p.side] || 0) + 1);
  const area = p => [p.city, p.region].filter(Boolean).join(", ") || (p.country || "Unknown");
  const byArea = {}; plans.forEach(p => byArea[area(p)] = (byArea[area(p)] || 0) + 1);

  // how many plans placed each activity (once per plan), and how many have it in their pool
  const placedIn = {}, pooledIn = {}, byMonth = Array.from({ length: 12 }, () => ({}));
  plans.forEach(p => {
    new Set(p.placed.map(x => x[0])).forEach(id => placedIn[id] = (placedIn[id] || 0) + 1);
    new Set(p.pool).forEach(id => pooledIn[id] = (pooledIn[id] || 0) + 1);
    p.placed.forEach(([id, d]) => { const m = Number(d.slice(5, 7)) - 1; if (m >= 0 && m < 12) byMonth[m][id] = (byMonth[m][id] || 0) + 1; });
  });
  const most = Object.entries(placedIn).sort((a, b) => b[1] - a[1] || nm(a[0]).localeCompare(nm(b[0]))).slice(0, 25);
  // least planned: every known activity on a side that has plans, fewest first (zero included)
  const sidesUsed = Object.keys(bySide).filter(s => bySide[s]);
  const known = Object.entries(N).filter(([id, v]) => sidesUsed.some(s => v.side === s || v.side === "both"));
  const least = known.map(([id]) => [id, placedIn[id] || 0]).sort((a, b) => a[1] - b[1] || nm(a[0]).localeCompare(nm(b[0]))).slice(0, 25);
  const ev = (await DB.prepare(`SELECT activity_id, kind, SUM(n) AS n FROM events WHERE day >= ?1 GROUP BY activity_id, kind ORDER BY n DESC LIMIT 40`).bind(since30.slice(0, 10)).all()).results;

  const table = (head, rows) => `<div class="tw"><table><thead><tr>${head.map(h => `<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.length ? rows.join("") : `<tr><td colspan="${head.length}" class="mut">Nothing yet</td></tr>`}</tbody></table></div>`;
  const actCell = id => `${esc(nm(id))}${N[id] ? "" : ` <span class="mut">(${esc(id)})</span>`}`;
  const planCards = plans.slice(0, 300).map((p, i) => {
    const months = {};
    p.placed.slice().sort((a, b) => a[1].localeCompare(b[1])).forEach(([id, d]) => (months[d.slice(0, 7)] ||= []).push(nm(id)));
    const list = Object.entries(months).map(([m, ids]) => `<li><b>${MON[Number(m.slice(5)) - 1]} ${m.slice(0, 4)}:</b> ${esc([...new Set(ids)].join(", "))}</li>`).join("");
    return `<details class="card"><summary><b>Plan ${i + 1}</b> · ${esc(SIDE[p.side] || p.side)} · ${esc(area(p))} · ${p.placed.length} planned, ${p.pool.length} in pool</summary>
      <p class="mut">Starts ${esc(p.start_month)} for ${p.months} months · last saved ${esc(p.updated_at.slice(0, 10))}</p>${list ? `<ul>${list}</ul>` : `<p class="mut">Nothing on the calendar yet.</p>`}</details>`;
  }).join("");

  const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Plan tracker · Youth Activity Guide</title>
<style>
:root{--bg:#f6f4ef;--fg:#1d2a24;--muted:#5d6b63;--line:#e3ded3;--surface:#fff;--accent:#24603f}
@media (prefers-color-scheme:dark){:root{--bg:#141a17;--fg:#e9efe9;--muted:#a3b0a8;--line:#2c3631;--surface:#1b2320;--accent:#7fc79b}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 "Source Sans 3",-apple-system,Segoe UI,Roboto,sans-serif}
main{max-width:1100px;margin:0 auto;padding:20px 16px 60px}h1{font-family:"Bricolage Grotesque",inherit;font-size:1.7rem;margin:0 0 4px}h2{font-size:1.1rem;margin:0 0 8px}
.mut{color:var(--muted)}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:16px 0}
.stat,.box,.card{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:12px 14px}.stat .v{font-size:1.8rem;font-weight:800}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px;margin:14px 0}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}th{font-size:.8rem;text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}td.n{text-align:right;font-variant-numeric:tabular-nums}
.card{margin:8px 0}.card summary{cursor:pointer;min-height:32px}.card ul{margin:8px 0 0;padding-left:18px}
</style></head><body><main>
<h1>What's being planned</h1>
<p class="mut">Anonymous counts from plans saved on youthactivityguide.org. No ward names, notes, emails or plan codes are shown here. Area comes from the network location when a plan was made, so it's approximate.</p>
<div class="grid">
<div class="stat"><div class="v">${plans.length}</div>plans</div>
<div class="stat"><div class="v">${active}</div>saved in the last 30 days</div>
<div class="stat"><div class="v">${bySide.ym || 0}</div>Young Men</div>
<div class="stat"><div class="v">${bySide.yw || 0}</div>Young Women</div>
</div>
<div class="cols">
<section class="box"><h2>Most planned</h2>${table(["Activity", "Plans"], most.map(([id, n]) => `<tr><td>${actCell(id)}</td><td class="n">${n}</td></tr>`))}</section>
<section class="box"><h2>Least planned</h2><p class="mut" style="margin:0 0 6px">On the sides that have plans, fewest first.</p>${table(["Activity", "Plans"], least.map(([id, n]) => `<tr><td>${actCell(id)}</td><td class="n">${n}</td></tr>`))}</section>
</div>
<div class="cols">
<section class="box"><h2>By area</h2>${table(["Area", "Plans"], Object.entries(byArea).sort((a, b) => b[1] - a[1]).slice(0, 40).map(([a, n]) => `<tr><td>${esc(a)}</td><td class="n">${n}</td></tr>`))}</section>
<section class="box"><h2>Last 30 days</h2><p class="mut" style="margin:0 0 6px">Times an activity was added to a pool or first put on a calendar.</p>${table(["Activity", "Added", "Placed"], (() => { const m = {}; ev.forEach(e => { (m[e.activity_id] ||= { pool: 0, place: 0 })[e.kind] = e.n; }); return Object.entries(m).sort((a, b) => (b[1].pool + b[1].place) - (a[1].pool + a[1].place)).slice(0, 25).map(([id, v]) => `<tr><td>${actCell(id)}</td><td class="n">${v.pool}</td><td class="n">${v.place}</td></tr>`); })())}</section>
</div>
<section class="box"><h2>What's done when</h2><p class="mut" style="margin:0 0 6px">Top activities on the calendar in each month, all years together.</p>${table(["Month", "Most planned that month"], byMonth.map((m, i) => { const top = Object.entries(m).sort((a, b) => b[1] - a[1]).slice(0, 6); return top.length ? `<tr><td>${MON[i]}</td><td>${top.map(([id, n]) => `${esc(nm(id))} <span class="mut">(${n})</span>`).join(", ")}</td></tr>` : ""; }).filter(Boolean))}</section>
<h2 style="margin-top:20px">Plans</h2><p class="mut" style="margin:0 0 6px">Newest first. Numbered here only; nothing identifies the ward.</p>
${planCards || `<p class="mut">No plans yet.</p>`}
</main></body></html>`;
  return new Response(html, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "referrer-policy": "no-referrer", "x-robots-tag": "noindex, nofollow", "x-frame-options": "DENY" } });
}
