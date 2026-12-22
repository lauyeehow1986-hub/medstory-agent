/**
 * MedStory-Agent Serverless Proxy (Cloudflare Worker)
 * Safely shields API keys from static GitHub Pages frontends with strict CORS allowlisting.
 */
const ALLOWED_ORIGINS = new Set([
  "https://lauyeehow1986-hub.github.io",
  "http://localhost:8000",
  "http://127.0.0.1:8000"
]);

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    const corsHeaders = {
      "Access-Control-Allow-Origin": ALLOWED_ORIGINS.has(origin) ? origin : "https://lauyeehow1986-hub.github.io",
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Vary": "Origin"
    };
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: corsHeaders });
    if (request.method !== "POST") return new Response(JSON.stringify({ error: "Method not allowed" }), { status: 405, headers: { ...corsHeaders, "Content-Type": "application/json" } });
    if (!ALLOWED_ORIGINS.has(origin)) return new Response(JSON.stringify({ error: "Origin not permitted" }), { status: 403, headers: { ...corsHeaders, "Content-Type": "application/json" } });
    if (!env.GEMINI_API_KEY) return new Response(JSON.stringify({ error: "Server API key not configured" }), { status: 500, headers: { ...corsHeaders, "Content-Type": "application/json" } });

    let payload;
    try { payload = await request.json(); } catch { return new Response(JSON.stringify({ error: "Invalid JSON payload" }), { status: 400, headers: { ...corsHeaders, "Content-Type": "application/json" } }); }

    const model = typeof payload.model === "string" ? payload.model : "gemini-2.5-flash";
    const upstreamUrl = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent?key=${env.GEMINI_API_KEY}`;
    const upstreamResp = await fetch(upstreamUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ contents: payload.contents, generationConfig: payload.generationConfig || {} })
    });
    const text = await upstreamResp.text();
    return new Response(text, { status: upstreamResp.status, headers: { ...corsHeaders, "Content-Type": "application/json" } });
  }
};
