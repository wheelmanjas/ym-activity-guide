// /v/<view id>  → the planner showing a view-only copy
export const onRequestGet = ({ request, params }) => {
  const v = String(params.vid || "");
  return Response.redirect(new URL(/^[A-Za-z0-9_-]{16,40}$/.test(v) ? "/#view=" + v : "/#plan", request.url).toString(), 302);
};
