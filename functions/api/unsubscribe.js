// /api/unsubscribe?p=<plan id>&h=<email hash>&t=<signed token>
// GET shows a confirm button (so mail scanners that open links don't remove anyone); POST removes the email.
import { db, wrap, hmac, safeEqual } from "../_lib/util.js";

const page = (title, body) => new Response(`<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>${title}</title>
<style>body{margin:0;font:16px/1.5 -apple-system,Segoe UI,Roboto,sans-serif;background:#f6f4ef;color:#1d2a24}main{max-width:480px;margin:10vh auto;background:#fff;border:1px solid #e3ded3;border-radius:12px;padding:24px}button{font:inherit;font-weight:700;background:#24603f;color:#fff;border:0;border-radius:8px;padding:12px 18px;min-height:44px;cursor:pointer}a{color:#24603f}</style></head>
<body><main><h1 style="font-size:1.3rem;margin-top:0">${title}</h1>${body}</main></body></html>`, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "referrer-policy": "no-referrer" } });

async function check(env, url) {
  const p = url.searchParams.get("p") || "", h = url.searchParams.get("h") || "", t = url.searchParams.get("t") || "";
  if (!/^[A-Za-z0-9_-]{10,40}$/.test(p) || !/^[a-f0-9]{64}$/.test(h)) return null;
  return safeEqual(await hmac(env, "unsub:" + p + ":" + h), t) ? { p, h } : null;
}
const esc = s => s.replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

export const onRequestGet = wrap(async ({ request, env }) => {
  const url = new URL(request.url);
  if (!(await check(env, url))) return page("Link not valid", `<p>This link isn't valid. It may have been copied only in part.</p><p><a href="/">Youth Activity Guide</a></p>`);
  return page("Remove your email from this plan?", `<p>You won't get emails about this plan, and your email won't find it any more. The plan itself isn't changed.</p>
<form method="post" action="${esc(url.pathname + url.search)}"><button type="submit">Remove my email</button></form>`);
});
export const onRequestPost = wrap(async ({ request, env }) => {
  const url = new URL(request.url);
  const ok = await check(env, url);
  if (!ok) return page("Link not valid", `<p>This link isn't valid.</p>`);
  const DB = await db(env);
  await DB.prepare(`DELETE FROM plan_emails WHERE plan_id = ?1 AND email_hash = ?2`).bind(ok.p, ok.h).run();
  return page("Your email was removed", `<p>Your email is no longer on this plan. Anyone with the plan's link can still open it.</p><p><a href="/">Youth Activity Guide</a></p>`);
});
