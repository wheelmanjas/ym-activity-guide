import { hit, ipKey } from "./util.js";
// code lookups: guessing codes is the main abuse risk, so wrong codes are capped per caller
export async function lookupGuard(DB, env, request) {
  const ip = await ipKey(env, request);
  if (!(await hit(DB, "get:ip:" + ip, Number(env.GET_LIMIT || 1200), 3600))) return { blocked: true, ip };
  const r = await DB.prepare(`SELECT n, exp FROM rl WHERE k = ?1`).bind("miss:ip:" + ip).first();
  if (r && r.exp > Date.now() && r.n >= Number(env.MISS_LIMIT || 30)) return { blocked: true, ip };
  return { blocked: false, ip, miss: () => hit(DB, "miss:ip:" + ip, Number(env.MISS_LIMIT || 30), 3600) };
}
