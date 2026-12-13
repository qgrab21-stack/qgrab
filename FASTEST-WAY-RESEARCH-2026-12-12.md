# QGrab Fastest-Way Research — 2026-12-12

GitHub/web research (Dec 2026) on top of `SPEED-2026-12-12.md` +
`SPEED2-2026-12-12.md` (gzip, fail-fast timeouts, parallel ASR,
Ant Ling-first cascade, keep-warm fix — not repeated here).

## THE ANSWER FIRST: biggest single win + fastest repos

**Biggest speed win for QGrab: make YouTube extraction actually
work, fast — current yt-dlp + a JS runtime (EJS) + spare-account
cookies + bgutil PO-token provider in the same container.**
Why this one: YouTube is the only feature that is both broken AND
the slowest (60–105 s spinner → error live; 15–36 s fail-fast
after today's deploy). Every other feature is already 1–25 s.
Turning YouTube into a ~3–15 s success is a bigger visitor-visible
win than all micro-optimisations combined. Concrete gap found in
this research: **`deploy/Dockerfile` has no Deno/Node** — since
yt-dlp 2025.11.12, YouTube extraction without a JS runtime (EJS
challenge solving) silently loses formats/clients, which itself
can look like "slow spinner then error." Adding Node 22 (shared
with bgutil) is step zero.

**Fastest relevant GitHub repos (alive, with evidence):**

| Repo | What it is | Stars / activity (Dec 2026) | Use for QGrab |
|---|---|---|---|
| [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) | The extractor itself | ~150k★, monthly stable + nightly | Keep current; `yt-dlp[default]` for EJS |
| [imputnet/cobalt](https://github.com/imputnet/cobalt) | Fastest popular open-source downloader backend (Node) | **~47.9k★**, +1.8k stars/30d, AGPL-3.0 API / CC BY-NC-SA web | Copy architecture ideas only (redirect/tunnel/local-processing); do NOT reuse web UI code or their public API |
| [Brainicism/bgutil-ytdlp-pot-provider](https://github.com/Brainicism/bgutil-ytdlp-pot-provider) | PO-token provider, maintained by a yt-dlp maintainer | Featured in yt-dlp PO Token Guide; v2.0.2 Oct 2026 | Run HTTP server mode in-container, localhost only |
| [jim60105/bgutil-ytdlp-pot-provider-rs](https://github.com/jim60105/bgutil-ytdlp-pot-provider-rs) | Rust PO provider, ~10–30 MB vs Node ~50–120 MB | Smaller project; verify release recency | Lighter option for 512 MB if maintained |
| [zilliztech/GPTCache](https://github.com/zilliztech/GPTCache) | Semantic cache pattern | MIT; low maintenance now | Copy pattern only; RAM too big for QGrab (below) |

Honest ceiling: even cookies + PO token on a datacenter IP
works "sometimes-to-often," then breaks without warning. No
free trick makes YouTube from Render fast *and* dependable in
late 2026. Fail-fast + honest message (already coded) stays.

---

## Ranked techniques (speed gain vs effort/cost)

### Tier 1 — do these, free, high gain

1. **Node 22 + EJS in Docker image** (`pip install "yt-dlp[default]"`,
   `--js-runtimes node`). Correctness gate for YouTube; maybe part
   of current failure. One runtime shared with bgutil.
   Source: https://ytdlp.org/guides/yt-dlp-docker-js-runtime
2. **Spare-account cookies** exported the wiki way (private window →
   robots.txt → export → never reopen session), stored as secret,
   single-concurrency + `--sleep-requests 1` for YouTube. Strongest
   anti-bot-wall signal; account ban is a when, not if — never a
   personal/channel account.
   Source: https://github.com/yt-dlp/yt-dlp/wiki/extractors
3. **bgutil PO provider, HTTP mode, in-container, 127.0.0.1:4416
   only** (never public — unauthenticated). Complement to cookies,
   not replacement: README says PO does not bypass IP-based login
   restrictions common on datacenter IPs. Pair with `mweb` client
   per PO guide; A/B `default,-web` vs `tv_samsung,visionos`.
   Sources: https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide ;
   https://ytdlp.org/guides/yt-dlp-po-token-server
4. **Fix keep-warm math + pinger.** 750 free instance-hours/month
   shared: QGrab + QRLedger warm 24/7 exhausts it ~day 15–16 →
   both suspended. Keep only QGrab warm 24/7 (720–744 h) or both
   in a ~12 h window. GitHub Actions cron is unreliable for a
   15-min timer (delays/drops); use UptimeRobot free (5-min, 50
   monitors) or cron-job.org (1-min) as primary, Actions as backup.
   Source: https://render.com/articles/do-render-apps-sleep-or-have-cold-starts
5. **SSE streaming for Assistant + Script** (`fetch()` +
   ReadableStream client, `text/event-stream`, anti-buffering
   headers `Cache-Control: no-cache, no-transform` +
   `X-Accel-Buffering: no`, exclude from gzip, 15 s heartbeats).
   First text at TTFT ~0.4–0.6 s instead of full 2–4 s answer;
   40–80% perceived-latency cut in cited studies. Verify Ant Ling
   honours `stream:true`; buffer-until-first-token preserves
   Ant→Gemini fallback. Verify chunking on real Render with
   `curl -N` (no Render SSE docs exist).
   Sources: https://www.n4n.ai/blog/streaming-llm-responses-in-flask-with-server-sent-events/ ;
   https://objectgraph.com/blog/optimizing-sse-nginx-streaming/
6. **Gemini fallback = Flash-Lite + minimal thinking.**
   `gemini-3.5-flash-lite` median TTFT ~561 ms (Requesty, Sep–Nov
   2026); thinking off/minimal is the biggest TTFT lever. Free
   quota ~15 RPM/500 RPD Flash-Lite vs ~5 RPM/20 RPD Flash —
   Flash is disqualified as routine fallback. Verify quotas in
   AI Studio (forum-reported, not a stable table).
   Sources: https://www.requesty.ai/blog/fastest-llm-api-providers ;
   https://krater.ai/blog/ai-model-speed-index-november-2026

### Tier 2 — free, medium gain

7. **Fewer player clients, env-configurable.** Each client = extra
   Innertube requests. `default,-web` or pin `tv_samsung,visionos`;
   alive defaults Dec 2026, `ios`/`android`/`web_safari`/`tv` dead
   or broken — do not pin from old blog posts. A/B with `-v`.
   Source: https://github.com/yt-dlp/yt-dlp/issues/15042
8. **Redirect-first delivery (Cobalt architecture).** TikTok/FB/
   Pinterest CDN URLs often not IP-bound → redirect, zero Render
   bandwidth/CPU. Tunnel stream-through only when forced (YouTube
   googlevideo URLs are IP-bound). Never write to disk. Prefer
   muxed ≤720p / remux `-c copy`; browser-side merge
   (ffmpeg.wasm) for split streams removes worst CPU cost.
   Matters doubly if Render Hobby outbound is now 5 GB/mo
   (reported cut Apr 2026 — verify workspace).
   Source: https://github.com/imputnet/cobalt/blob/main/docs/api.md
9. **Exact-match AI cache + paste-prefetch.** SHA256(tool +
   normalised topic) TTL cache for tags/titles/keywords (hit ~1 ms,
   zero quota); on paste, debounce-prefetch metadata only (never
   AI generation — quota/abuse). Skeleton UI, optimistic echo.
10. **Static fingerprint + immutable headers; precompressed brotli
    for static.** Repeat visits skip static entirely; brotli
    15–25% smaller than gzip (77 KB → ~60 KB) but dynamic brotli
    is CPU-heavy on 0.1 CPU — precompress static only.
11. **Download tuning:** `-N 4` fragments (8 max), aria2c lowered
    to `-x 4 -s 4` for plain HTTP only, A/B `--http-chunk-size 10M`,
    `--throttled-rate 100K`. 16-way parallelism is wrong for
    512 MB/0.1 CPU. Sources: https://aria2.org/guides/yt-dlp/
12. **Combined AI call** for tags+titles+keywords (one TTFT, one
    quota unit) + tight `max_output_tokens`; NDJSON streaming if
    streaming structured tools at all.

### Tier 3 — flagged paid / later

13. **Render Starter $7/mo** — no spin-down, 0.5 CPU vs ~0.1 free
    (~5×). Cleanest paid jump; QRLedger then gets full 750 free
    hours. Bigger real gain than brotli/Redis/async combined.
14. **Custom domain (~$10/yr) + Cloudflare free CDN** — impossible
    without a domain (no control of onrender.com zone);
    `workers.dev` proxy is a hack, not CDN. Cloudflare caches
    static by default, HTML only via Cache Rule; cache HITs don't
    wake Render (keep-warm must bypass cache); ~100 s edge timeout
    → long work needs job+poll/streaming heartbeat first.
    Source: https://render.com/docs/configure-cloudflare-dns
15. **Oracle Always Free VPS** (2 OCPU/12 GB ARM after Jun 2026 cut)
    — most generous free home for both apps; high ops, card
    required, idle-reclaim risk. Fly/Railway/Koyeb/HF Spaces are
    effectively paid for always-on in late 2026.
16. **Redis (Upstash free)** only if cache must survive spin-down;
    at 1 gunicorn worker in-memory cache is already coherent.

### Not recommended

- **Public Invidious/Piped/Cobalt instances as backend** — dead
  or unreliable in 2026 (4 clearnet Invidious instances, 1 API
  open; Piped API down/intermittent), against operators' terms,
  spends strangers' IP reputation.
- **Residential proxy rotation, WARP egress, account farms/cookie
  pools, captcha solvers, TLS impersonation to evade YouTube** —
  bot-evasion beyond normal cookies; cost + ban risk.
- **PO-token generation** is flagged honestly: documented yt-dlp
  community practice, but emulates BotGuard attestation and
  likely breaches YouTube ToS for a public downloader. Same
  category as cookies-for-public-downloads. Owner's conscious
  decision.
- **FastAPI/Quart rewrite, gevent/eventlet** — near-zero gain,
  real breakage risk with yt-dlp/ffmpeg subprocesses. Stay Flask
  1 worker × threads (test 12–16 threads; measure RSS first).
- **Semantic cache in-process** — embedding model ~150 MB+ RAM on
  512 MB alongside Flask+yt-dlp = OOM risk; false hits on tags.
- **Self-hosting Cobalt beside Flask** on one free instance —
  Node + ffmpeg peaks ~1 GB; solves neither IP wall nor cookies.
  AGPL-3.0 API, CC BY-NC-SA web (non-commercial) — ideas only.

## Dead in 2026 — stop chasing

`ios`/`android` fast clients, `web_safari` pinning, manual PO
tokens (video-ID-bound now), OAuth login for yt-dlp, aria2c for
HLS/DASH (removed after CVE), any client combo from a blog post
older than ~2 months without re-testing.
