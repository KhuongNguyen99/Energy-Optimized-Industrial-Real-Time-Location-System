// Hosted on Supabase. An operator registers the SHA-256 digest of both randomly
// generated codes in advance. A public API key alone cannot enroll a device.
const base = Deno.env.get("SUPABASE_URL")!;
const service = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const headers = {apikey: service, Authorization: "Bearer " + service,
                 "Content-Type": "application/json"};
const fail = (n: number) => new Response("Enrollment unavailable", {status:n});

Deno.serve(async req => {
  if (req.method !== "POST") return fail(405);
  const body = await req.json().catch(() => null);
  if (!body || ![body.gateway,body.viewer].every(code =>
    typeof code === "string" && /^[0-9a-f]{24}\.[A-Za-z0-9_-]{43}$/.test(code))
    || body.gateway === body.viewer) return fail(400);
  const bytes = new TextEncoder().encode(body.gateway + "\n" + body.viewer);
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  const digest = Array.from(hash, b => b.toString(16).padStart(2, "0")).join("");
  const grant = base + "/rest/v1/uwb_enrollment?digest=eq." + digest +
                "&expires_at=gt." + encodeURIComponent(new Date().toISOString());
  const check = await fetch(grant, {headers});
  if (!check.ok || (await check.json()).length !== 1) return fail(403);

  for (const role of ["gateway", "viewer"]) {
    const [id, password] = body[role].split(".");
    const email = "uwb-" + id + "@example.com";
    const user = await fetch(base + "/auth/v1/admin/users", {
      method:"POST", headers, body:JSON.stringify({
        email, password, email_confirm:true, app_metadata:{uwb_role:role}
      })
    });
    if (!user.ok) {
      // Retry after a partial enrollment. Never modify an existing account.
      const login = await fetch(base + "/auth/v1/token?grant_type=password", {
        method:"POST", headers, body:JSON.stringify({email,password})
      });
      if (!login.ok || (await login.json()).user?.app_metadata?.uwb_role !== role)
        return fail(409);
    }
  }
  const used = await fetch(grant, {method:"DELETE",headers});
  return used.ok ? new Response(null, {status:204}) : fail(503);
});
