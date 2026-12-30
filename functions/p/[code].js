// /p/TEAL-4821  → the planner with that plan open (the page is a single file with hash routes)
import { normCode, showCode } from "../_lib/util.js";
export const onRequestGet = ({ request, params }) => {
  const c = normCode(decodeURIComponent(String(params.code || "")));
  return Response.redirect(new URL(c ? "/#plan=" + showCode(c) : "/#plan", request.url).toString(), 302);
};
