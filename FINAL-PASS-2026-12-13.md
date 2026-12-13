# QGrab Final Pass — 2026-12-13 (build 2026-12-13.43)

Research-driven final code pass on top of AUDIT / SPEED / SPEED2 /
FASTEST-WAY-RESEARCH (2026-12-12). Code only — nothing deployed,
nothing pushed (awaiting owner's GitHub token).

## Done

1. **YouTube JS runtime (EJS):** Node 22 binary copied into the
   Docker image (multi-stage, same bookworm/glibc base),
   `yt-dlp[default]` in requirements (ships EJS solver scripts),
   `js_runtimes: {node: {}}` in yt-dlp opts. Since yt-dlp
   2025.11.12 YouTube extraction without a JS runtime silently
   loses formats/clients — a likely part of the live failure.
2. **YouTube clients:** cascade now default → android_vr →
   tv_downgraded (weak SABR-era `web` dropped; fewer Innertube
   requests against the fail-fast budget). Env override
   `QGRAB_YT_PLAYER_CLIENTS` (e.g. `default,mweb`).
   Cookies via `QGRAB_YT_COOKIES_B64` verified already wired
   (YouTube URLs only, private temp file).
3. **Download fragments:** `concurrent_fragment_downloads: 4`
   (-N 4) for HLS/DASH merges.
4. **Vimeo/Dailymotion honesty:** audit extraction failed for
   both from a datacenter IP, so chips demoted to beta with `*`,
   homepage note and tool list + platform taglines now say
   "currently unavailable" like Reddit. Re-verify live from
   Render after deploy; if they work there, graduate them back.
   (They were live-verified working 2026-11-16, so this may be
   IP-dependent — honesty until re-proven.)
5. **Gemini fallback:** Flash-Lite is now the first fallback
   (fastest TTFT, ~15 RPM/500 RPD free vs Flash ~5/20).
   thinkingBudget 0 already set; GEMINI_MODEL env override kept.
6. **Keep-warm hours fix:** workflow now warms QGrab only
   05:00–00:59 PKT (20 h/day ≈ 600 h/month) instead of 24/7
   (720–744 h). Render free pool is 750 h/month shared with
   QRLedger; 24/7 warming would exhaust it ~day 15–16 and
   suspend both. QRLedger deliberately not pinged. Math +
   UptimeRobot recommendation documented in the workflow.
7. **Paste-prefetch:** pasting a complete link starts the
   /api/info lookup in the background (debounced 700 ms, once
   per URL, metadata only); pressing Download reuses it.
   Failed prefetch is forgotten and submit retries normally.
8. **Static caching:** stale-while-revalidate added to the
   existing 1-week static cache.
9. Build bumped to 2026-12-13.43; new tests/test_final_pass.py
   (7 tests).

Already present from earlier passes (not redone): gzip, exact-
match AI cache, Ant Ling-first cascade with Gemini fallback,
fail-fast timeouts, parallel ASR, Script/Prompts cache reuse,
parallel search engines, info/search/thumbnail caches.

## Skipped, with reasons

- **SSE streaming for Assistant:** Ant Ling `stream:true` is
  unverified, and safe fallback needs buffer-until-first-token
  plus a new streaming client in the widget — large, risky
  change on the eve of deploy. Assistant already answers in
  ~2–7 s. Revisit after deploy with a live stream test.
- **Redirect-first delivery (Cobalt-style):** direct CDN
  redirects lose the proper filename and some CDNs 403 without
  the headers the proxy sends; behaviour regression risk for
  every working downloader. Proxy + download-slot gate stays.
- **Brotli:** dynamic brotli is CPU-heavy on ~0.1 CPU; gzip
  already cuts the homepage 300 KB → 77 KB. Precompressed
  static gains little (static is mostly images).
- **Static fingerprint/immutable:** assets are referenced from
  many templates + service worker; 1-week cache + SWR is the
  safe equivalent without a build step.
- **Combined AI calls:** tools are separate user actions and
  exact-match cache already removes repeat cost.
- **bgutil PO-token provider:** ToS-grey (BotGuard emulation),
  owner's conscious decision; env client override is ready for
  it (`default,mweb`) if he approves.
- **Paid items:** Render Starter $7/mo, custom domain +
  Cloudflare — owner's investment decision.

## Tests

- Python: 39/40 suites pass. tests/test_assistant.py has one
  pre-existing failure (test_widget_composer_inline_hardening,
  28/29) that also fails on the previous commit ad2ab01 —
  not caused by this pass.
- JS: 6/6 suites pass.

## Expected per-module times after deploy (warm instance)

| Module | Expected |
|---|---|
| Homepage | ~1 s (77 KB gzip; repeat visits cached static) |
| Paste link → formats (TikTok/FB/Pinterest) | ~2–4 s, often already done via prefetch when Download is pressed |
| YouTube formats | ~3–15 s success with Node/EJS (+ cookies when set); honest error ~15–36 s worst case if IP-walled |
| AI Assistant | ~2–7 s (Ant Ling first) |
| AI Tags/Keywords/Title/Hashtag/Channel | ~2–5 s; repeat topic ~instant (cache) |
| Thumbnail Idea | ~10–20 s |
| Script | ~10–25 s |
| Prompts (after Script) | ~3–10 s |
| Search (with Serper key) | ~1–3 s |
| Merged/MP3 download | faster fragments (-N 4); still bound by free CPU |
| Cold wake (outside warm window) | ~50 s first visitor |

## Owner-only remaining steps

1. GitHub token (repo scope) so code can be pushed → Render
   reconnect to qgrab21-stack/qgrab → Manual Deploy.
2. Spare-account YouTube cookies into `QGRAB_YT_COOKIES_B64`.
3. `QGRAB_SERPER_API_KEY` (lights Search), Neon `DATABASE_URL`,
   `SUPPORT_INBOX_KEY` on Render.
4. Domain purchase decision; optional UptimeRobot monitor.
5. After deploy: live re-verify Vimeo/Dailymotion + YouTube.
