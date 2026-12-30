/* Email transport behind one interface:  sendEmail(env, DB, {to, subject, html, text}) -> {ok, reason}
   EMAIL_PROVIDER picks the adapter:
     resend     (default)  Resend REST API, env RESEND_API_KEY           (free tier: 100/day, 3,000/month)
     cloudflare            Cloudflare Email Service REST API, env CF_EMAIL_TOKEN + CF_ACCOUNT_ID
     binding               a send_email binding named EMAIL (Workers only today; kept in case Pages exposes it)
     mock                  local testing only: writes the message to a dev_outbox table, sends nothing
   A daily cap (EMAIL_DAILY_CAP, default 90) keeps us under the Resend free limit; over it, sends are
   refused with reason "cap" and the page tells the leader to copy their link instead. */
import { hit, today } from "./util.js";

export const fromAddress = env => env.EMAIL_FROM || "Youth Activity Guide <plans@youthactivityguide.org>";
const splitFrom = env => { const f = /^(.*)<([^>]+)>\s*$/.exec(fromAddress(env)); return f ? { address: f[2].trim(), name: f[1].trim() } : { address: fromAddress(env).trim() }; };

const adapters = {
  async resend(env, m) {
    if (!env.RESEND_API_KEY) return { ok: false, reason: "not-configured" };
    const r = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: { authorization: "Bearer " + env.RESEND_API_KEY, "content-type": "application/json" },
      body: JSON.stringify({ from: fromAddress(env), to: [m.to], subject: m.subject, html: m.html, text: m.text, headers: m.headers || {} }),
    });
    if (!r.ok) { console.error("resend", r.status, (await r.text()).slice(0, 300)); return { ok: false, reason: "provider-" + r.status }; }
    return { ok: true };
  },
  async cloudflare(env, m) {
    if (!env.CF_EMAIL_TOKEN || !env.CF_ACCOUNT_ID) return { ok: false, reason: "not-configured" };
    const r = await fetch(`https://api.cloudflare.com/client/v4/accounts/${encodeURIComponent(env.CF_ACCOUNT_ID)}/email/sending/send`, {
      method: "POST",
      headers: { authorization: "Bearer " + env.CF_EMAIL_TOKEN, "content-type": "application/json" },
      body: JSON.stringify({ from: splitFrom(env), to: m.to, subject: m.subject, html: m.html, text: m.text, headers: m.headers || {} }),
    });
    if (!r.ok) { console.error("cf email", r.status, (await r.text()).slice(0, 300)); return { ok: false, reason: "provider-" + r.status }; }
    return { ok: true };
  },
  async binding(env, m) {
    if (!env.EMAIL || !env.EMAIL.send) return { ok: false, reason: "not-configured" };
    const f = splitFrom(env);
    await env.EMAIL.send({ from: f.name ? { email: f.address, name: f.name } : f.address, to: m.to, subject: m.subject, html: m.html, text: m.text, headers: m.headers || {} });
    return { ok: true };
  },
  async mock(env, m, DB) {
    await DB.prepare(`CREATE TABLE IF NOT EXISTS dev_outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, to_addr TEXT, subject TEXT, text TEXT, html TEXT)`).run();
    await DB.prepare(`INSERT INTO dev_outbox (at, to_addr, subject, text, html) VALUES (?1, ?2, ?3, ?4, ?5)`).bind(new Date().toISOString(), m.to, m.subject, m.text, m.html).run();
    return { ok: true };
  },
};

export async function sendEmail(env, DB, m) {
  const name = (env.EMAIL_PROVIDER || "resend").toLowerCase();
  const fn = adapters[name];
  if (!fn) return { ok: false, reason: "unknown-provider" };
  const cap = Number(env.EMAIL_DAILY_CAP || 90);
  if (!(await hit(DB, "mail:day:" + today(), cap, 86400))) return { ok: false, reason: "cap" };
  try { return await fn(env, m, DB); }
  catch (e) { console.error("email send failed", e && e.message); return { ok: false, reason: "error" }; }
}

/* ---------------------------------------------------------------- message bodies */
const escH = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const sideName = s => s === "yw" ? "YW" : "YM";
const year = start => String(start || "").slice(0, 4);
const wrapHtml = inner => `<!doctype html><html><body style="margin:0;padding:24px;background:#f6f4ef;font-family:-apple-system,Segoe UI,Roboto,sans-serif;color:#1d2a24;line-height:1.5"><div style="max-width:560px;margin:0 auto;background:#fff;border:1px solid #e3ded3;border-radius:12px;padding:24px">${inner}<p style="margin:24px 0 0;font-size:12px;color:#6b6b6b">Youth Activity Guide · youthactivityguide.org. We only use your email to send you links to your plans. No newsletters.</p></div></body></html>`;

// p = {label, side, start, code, editUrl, viewUrl, removeUrl}
export function planLinkEmail(p) {
  const title = [p.label, sideName(p.side), year(p.start)].filter(Boolean).join(" ");
  const subject = `Your Youth Activity Plan — ${title} (${p.code})`;
  const text = [
    `Here's the link to your plan${p.label ? " for " + p.label : ""}.`,
    ``,
    `Open and edit your plan: ${p.editUrl}`,
    `View-only link (for youth and parents): ${p.viewUrl}`,
    `Plan code: ${p.code}`,
    ``,
    `Anyone with the edit link can change the plan, so share it with your presidency and advisers only.`,
    `Released from your calling? Forward this email to whoever replaces you.`,
    ``,
    `Don't want emails about this plan? Remove your email: ${p.removeUrl}`,
  ].join("\n");
  const html = wrapHtml(`<h1 style="font-size:20px;margin:0 0 8px">Your Youth Activity Plan</h1>
<p style="margin:0 0 16px">${p.label ? escH(title) : "Here's the link to your plan."}</p>
<p style="margin:0 0 16px"><a href="${escH(p.editUrl)}" style="display:inline-block;background:#24603f;color:#fff;text-decoration:none;font-weight:700;padding:12px 18px;border-radius:8px">Open my plan</a></p>
<p style="margin:0 0 6px">Plan code: <strong style="font-family:monospace;font-size:16px">${escH(p.code)}</strong></p>
<p style="margin:0 0 16px">View-only link for youth and parents: <a href="${escH(p.viewUrl)}">${escH(p.viewUrl)}</a></p>
<p style="margin:0 0 8px">Anyone with the edit link can change the plan, so share it with your presidency and advisers only.</p>
<p style="margin:0 0 16px"><strong>Released from your calling?</strong> Forward this email to whoever replaces you.</p>
<p style="margin:0;font-size:13px"><a href="${escH(p.removeUrl)}" style="color:#6b6b6b">Remove my email from this plan</a></p>`);
  return { subject, text, html };
}

// plans = [{label, side, start, code, editUrl, viewUrl, removeUrl}]
export function recoveryEmail(plans) {
  const subject = plans.length === 1 ? `Your Youth Activity Plan link (${plans[0].code})` : `Your ${plans.length} Youth Activity Plan links`;
  const line = p => `${[p.label, sideName(p.side), year(p.start)].filter(Boolean).join(" ")} (${p.code})`;
  const text = [
    `You asked for the links to your plans.`, ``,
    ...plans.flatMap(p => [line(p), `  Open and edit: ${p.editUrl}`, `  View only: ${p.viewUrl}`, `  Remove my email from this plan: ${p.removeUrl}`, ``]),
    `Released from your calling? Forward this email to whoever replaces you.`,
    `Didn't ask for this? You can ignore it.`,
  ].join("\n");
  const html = wrapHtml(`<h1 style="font-size:20px;margin:0 0 8px">Your plan links</h1>
<p style="margin:0 0 16px">You asked for the links to your plans.</p>
${plans.map(p => `<div style="border-top:1px solid #e3ded3;padding:12px 0"><p style="margin:0 0 6px;font-weight:700">${escH(line(p))}</p>
<p style="margin:0 0 4px"><a href="${escH(p.editUrl)}">Open and edit</a> · <a href="${escH(p.viewUrl)}">View only</a></p>
<p style="margin:0;font-size:13px"><a href="${escH(p.removeUrl)}" style="color:#6b6b6b">Remove my email from this plan</a></p></div>`).join("")}
<p style="margin:16px 0 0"><strong>Released from your calling?</strong> Forward this email to whoever replaces you.</p>
<p style="margin:8px 0 0;font-size:13px;color:#6b6b6b">Didn't ask for this? You can ignore it.</p>`);
  return { subject, text, html };
}
