// Cloudflare Worker voor de e-mailmeldingen van Football Ticket Scout.
//
// Bewaart aanmeldingen (met dubbele opt-in), verstuurt mails via Brevo en regelt afmelden.
// Instellingen (in Cloudflare onder Settings > Variables and Secrets):
//   BREVO_KEY       (geheim)  API-sleutel van Brevo
//   SLEUTEL         (geheim)  zelfgekozen wachtwoord; de dagelijkse update gebruikt dit om meldingen te laten versturen
//   SITE            (tekst)   https://footballticketscout.com
//   AFZENDER_EMAIL  (tekst)   bijvoorbeeld meldingen@footballticketscout.com
//   AFZENDER_NAAM   (tekst)   Football Ticket Scout
//   CONTACT         (tekst)   e-mailadres voor vragen (staat onderaan elke mail)
// Opslag (Bindings > KV namespace): variabelenaam MELD

const EMAIL = /^[^\s@]{1,64}@[^\s@]{1,190}\.[^\s@]{2,}$/;
const MAX_PER_EMAIL_PER_DAG = 5;
const MAX_PER_IP_PER_DAG = 20;
const MAX_PER_LIJST = 2000;

const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function hash(t) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t));
  return [...new Uint8Array(b)].slice(0, 12).map((x) => x.toString(16).padStart(2, "0")).join("");
}

function cors(env) {
  return { "Access-Control-Allow-Origin": env.SITE, "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type", "Vary": "Origin" };
}

function json(env, data, status = 200) {
  return new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json", ...cors(env) } });
}

function pagina(env, taal, titel, tekst) {
  const html = `<!DOCTYPE html><html lang="${taal}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>${esc(titel)}</title>
<style>body{font-family:system-ui,sans-serif;max-width:34rem;margin:12vh auto;padding:0 1rem;line-height:1.5;color:#1a1a1a}a{color:#0b5cd5}</style></head>
<body><h1>${esc(titel)}</h1><p>${esc(tekst)}</p><p><a href="${esc(env.SITE)}${taal === "en" ? "/en/" : "/"}">Football Ticket Scout</a></p></body></html>`;
  return new Response(html, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });
}

async function brevo(env, body) {
  const r = await fetch("https://api.brevo.com/v3/smtp/email", {
    method: "POST",
    headers: { "api-key": env.BREVO_KEY, "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ sender: { name: env.AFZENDER_NAAM || "Football Ticket Scout", email: env.AFZENDER_EMAIL }, ...body }),
  });
  if (!r.ok) throw new Error("Brevo " + r.status + " " + (await r.text()).slice(0, 200));
}

function sleutelVan(club, datum) {
  return datum ? `s:wed:${club}:${datum}` : `s:club:${club}`;
}

// Lijsten voor één wedstrijd verlopen vanzelf een week na de wedstrijd.
async function bewaarLijst(env, sleutel, lijst) {
  const m = sleutel.match(/^s:wed:[a-z0-9-]+:(\d{4}-\d{2}-\d{2})$/);
  const opties = m ? { expiration: Math.floor(Date.parse(m[1] + "T23:59:59Z") / 1000) + 7 * 86400 } : undefined;
  await env.MELD.put(sleutel, JSON.stringify(lijst), opties);
}

async function leesLijst(env, sleutel) {
  const v = await env.MELD.get(sleutel, "json");
  return Array.isArray(v) ? v : [];
}

function mailKader(env, taal, inhoud, afmeldUrl) {
  const contact = env.CONTACT ? `<br>${taal === "en" ? "Questions" : "Vragen"}: ${esc(env.CONTACT)}` : "";
  const afmeld = afmeldUrl
    ? `<p style="color:#666;font-size:12px">${taal === "en" ? "You get this e-mail because you asked for it on Football Ticket Scout." : "Je krijgt deze e-mail omdat je erom hebt gevraagd op Football Ticket Scout."} <a href="${afmeldUrl}">${taal === "en" ? "Unsubscribe" : "Afmelden"}</a>${contact}</p>`
    : "";
  return `<div style="font-family:system-ui,sans-serif;font-size:15px;line-height:1.5;color:#1a1a1a;max-width:34rem">${inhoud}${afmeld}</div>`;
}

// ---------- aanmelden
async function aanmelden(request, env) {
  let d;
  try { d = await request.json(); } catch { return json(env, { ok: false, fout: "ongeldig" }, 400); }
  if (d.website) return json(env, { ok: true }); // verborgen veld: alleen bots vullen dit in
  const email = String(d.email || "").trim().toLowerCase();
  const club = String(d.club || "");
  const datum = d.datum ? String(d.datum) : "";
  const taal = d.taal === "en" ? "en" : "nl";
  if (!EMAIL.test(email) || email.length > 254) return json(env, { ok: false, fout: "email" }, 400);
  if (!/^[a-z0-9-]{1,60}$/.test(club) || (datum && !/^\d{4}-\d{2}-\d{2}$/.test(datum))) return json(env, { ok: false, fout: "ongeldig" }, 400);
  if (datum && datum < new Date().toISOString().slice(0, 10)) return json(env, { ok: false, fout: "verleden" }, 400);
  const naam = String(d.naam || "").slice(0, 80);
  const tegen = String(d.tegen || "").slice(0, 80);

  const ip = request.headers.get("CF-Connecting-IP") || "onbekend";
  for (const [k, max] of [["r:" + (await hash(email)), MAX_PER_EMAIL_PER_DAG], ["i:" + (await hash(ip)), MAX_PER_IP_PER_DAG]]) {
    const n = parseInt((await env.MELD.get(k)) || "0", 10);
    if (n >= max) return json(env, { ok: false, fout: "druk" }, 429);
    await env.MELD.put(k, String(n + 1), { expirationTtl: 86400 });
  }

  const sleutel = sleutelVan(club, datum);
  if ((await leesLijst(env, sleutel)).some((x) => x.e === email)) return json(env, { ok: true }); // al aangemeld; niets verklappen

  const token = crypto.randomUUID().replace(/-/g, "");
  await env.MELD.put("p:" + token, JSON.stringify({ email, club, datum, taal, naam, tegen }), { expirationTtl: 172800 });
  const link = `${new URL(request.url).origin}/bevestig?t=${token}`;
  const wat = datum ? `${naam} – ${tegen}` : naam;
  const en = taal === "en";
  const inhoud = en
    ? `<p>Please confirm that you want an e-mail when ticket sales start${datum ? " for" : " for new matches of"} <b>${esc(wat)}</b>.</p><p><a href="${link}" style="background:#0b5cd5;color:#fff;padding:10px 16px;border-radius:6px;text-decoration:none">Yes, e-mail me</a></p><p style="color:#666;font-size:12px">Didn't ask for this? Then just ignore this e-mail; nothing happens. The link is valid for 2 days.</p>`
    : `<p>Bevestig dat je een e-mail wilt krijgen zodra de kaartverkoop begint ${datum ? "voor" : "voor nieuwe wedstrijden van"} <b>${esc(wat)}</b>.</p><p><a href="${link}" style="background:#0b5cd5;color:#fff;padding:10px 16px;border-radius:6px;text-decoration:none">Ja, mail mij</a></p><p style="color:#666;font-size:12px">Heb je dit niet aangevraagd? Negeer deze e-mail dan; er gebeurt niets. De link is 2 dagen geldig.</p>`;
  try {
    await brevo(env, {
      to: [{ email }],
      subject: en ? "Confirm your ticket alert" : "Bevestig je kaartverkoop-melding",
      htmlContent: mailKader(env, taal, inhoud, ""),
    });
  } catch (f) {
    await env.MELD.delete("p:" + token);
    return json(env, { ok: false, fout: "mail" }, 502);
  }
  return json(env, { ok: true });
}

// ---------- bevestigen
async function bevestig(request, env) {
  const t = new URL(request.url).searchParams.get("t") || "";
  const p = /^[a-f0-9]{32}$/.test(t) ? await env.MELD.get("p:" + t, "json") : null;
  if (!p) return pagina(env, "nl", "Link niet meer geldig / Link no longer valid", "Deze bevestigingslink is verlopen of al gebruikt. Meld je opnieuw aan op de site. / This confirmation link has expired or was already used. Please sign up again on the site.");
  const sleutel = sleutelVan(p.club, p.datum);
  const lijst = await leesLijst(env, sleutel);
  if (!lijst.some((x) => x.e === p.email)) {
    if (lijst.length >= MAX_PER_LIJST) return pagina(env, p.taal, "Vol / Full", "Er zijn te veel aanmeldingen voor deze club. / Too many sign-ups for this club.");
    lijst.push({ e: p.email, t, l: p.taal, n: p.naam, g: p.tegen });
    await bewaarLijst(env, sleutel, lijst);
    await env.MELD.put("t:" + t, sleutel, { expirationTtl: 60 * 60 * 24 * 400 });
  }
  await env.MELD.delete("p:" + t);
  const en = p.taal === "en";
  return pagina(env, p.taal, en ? "You're signed up" : "Je bent aangemeld",
    en ? "Thanks! We will e-mail you as soon as the ticket sale moment is known. Every e-mail has an unsubscribe link." : "Bedankt! Je krijgt een e-mail zodra het verkoopmoment bekend is. In elke e-mail staat een afmeldlink.");
}

// ---------- afmelden
async function afmelden(request, env) {
  const u = new URL(request.url);
  const t = u.searchParams.get("t") || "";
  const taal = u.searchParams.get("l") === "en" ? "en" : "nl";
  const en = taal === "en";
  const sleutel = /^[a-f0-9]{32}$/.test(t) ? await env.MELD.get("t:" + t) : null;
  if (sleutel) {
    const lijst = (await leesLijst(env, sleutel)).filter((x) => x.t !== t);
    if (lijst.length) await bewaarLijst(env, sleutel, lijst); else await env.MELD.delete(sleutel);
    await env.MELD.delete("t:" + t);
  }
  return pagina(env, taal, en ? "Unsubscribed" : "Je bent afgemeld", en ? "You will no longer receive this alert." : "Je krijgt deze melding niet meer.");
}

// ---------- melden (alleen voor de dagelijkse update)
async function melden(request, env) {
  if (request.headers.get("Authorization") !== "Bearer " + env.SLEUTEL || !env.SLEUTEL) return new Response("nee", { status: 401 });
  let d;
  try { d = await request.json(); } catch { return new Response("ongeldig", { status: 400 }); }
  const events = (d.events || []).slice(0, 8);
  const uit = [];
  for (const ev of events) {
    const club = String(ev.club || ""), dag = String(ev.aftrap || "").slice(0, 10);
    if (!/^[a-z0-9-]{1,60}$/.test(club) || !/^\d{4}-\d{2}-\d{2}$/.test(dag)) continue;
    const gKey = `g:${club}:${dag}`;
    if (await env.MELD.get(gKey)) { uit.push({ club, dag, overgeslagen: "al gemeld" }); continue; }
    const wedKey = sleutelVan(club, dag);
    const ontvangers = [...(await leesLijst(env, wedKey)), ...(await leesLijst(env, sleutelVan(club, "")))];
    const gezien = new Set();
    const uniek = ontvangers.filter((x) => (gezien.has(x.e) ? false : gezien.add(x.e)));
    let verzonden = 0;
    for (const taal of ["nl", "en"]) {
      const groep = uniek.filter((x) => x.l === taal);
      if (!groep.length) continue;
      const en = taal === "en";
      const fases = (ev.fases || []).map((f) => `<li>${esc(en ? f.en : f.nl)}: <b>${esc(en ? f.datum_en : f.datum_nl)}</b></li>`).join("");
      const wat = `${esc(ev.naam)} – ${esc(ev.tegen)}`;
      const inhoud = en
        ? `<p>Good news: the ticket sale moment for <b>${wat}</b> (${esc(ev.aftrap_en)}) is known.</p><ul>${fases}</ul><p><a href="${esc(ev.url_en || ev.url)}">View the match on Football Ticket Scout</a></p><p style="color:#666;font-size:13px">We don't sell tickets: always buy from the club's official ticket site.</p>`
        : `<p>Goed nieuws: het verkoopmoment voor <b>${wat}</b> (${esc(ev.aftrap_nl)}) is bekend.</p><ul>${fases}</ul><p><a href="${esc(ev.url)}">Bekijk de wedstrijd op Football Ticket Scout</a></p><p style="color:#666;font-size:13px">Wij verkopen geen tickets: koop altijd via de officiële ticketsite van de club.</p>`;
      const afmeldBasis = `${new URL(request.url).origin}/afmelden?l=${taal}&t=`;
      await brevo(env, {
        subject: en ? `Ticket sale known: ${ev.naam} – ${ev.tegen}` : `Verkoopmoment bekend: ${ev.naam} – ${ev.tegen}`,
        htmlContent: mailKader(env, taal, inhoud, "{{params.AFMELD}}"),
        messageVersions: groep.map((x) => ({ to: [{ email: x.e }], params: { AFMELD: afmeldBasis + x.t } })),
      });
      verzonden += groep.length;
    }
    await env.MELD.put(gKey, "1", { expirationTtl: 60 * 60 * 24 * 90 });
    if (uniek.length) { // aanmeldingen voor precies deze wedstrijd zijn hiermee afgehandeld
      await env.MELD.delete(wedKey);
    }
    uit.push({ club, dag, verzonden });
  }
  return new Response(JSON.stringify({ ok: true, uit }), { headers: { "Content-Type": "application/json" } });
}

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    try {
      if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: cors(env) });
      if (pathname === "/aanmelden" && request.method === "POST") return await aanmelden(request, env);
      if (pathname === "/bevestig" && request.method === "GET") return await bevestig(request, env);
      if (pathname === "/afmelden" && request.method === "GET") return await afmelden(request, env);
      if (pathname === "/melden" && request.method === "POST") return await melden(request, env);
      return new Response("Football Ticket Scout meldingen", { status: 200 });
    } catch (f) {
      return new Response("Er ging iets mis: " + String(f.message || f).slice(0, 200), { status: 500 });
    }
  },
};
