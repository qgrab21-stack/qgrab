# QGrab build 2026-11-20.41 — blocking update gate on the old address

Owner's order (2026-11-20): the update notice on the old QGrab
address was not strict enough. Anyone still using the old QGrab
must NOT be able to use it at all until they tap the update
option, and that option must appear in the exact centre of the
screen.

## What changed (templates/_appupdatejs.html, old hostname only)

- The .40 behaviour (top banner + popup only on the first
  download, with a "Later" button that let the download proceed)
  is REPLACED by a blocking gate:
  - The moment any page opens on qgrab.onrender.com, a
    full-screen cover appears with a single "QGrab Update" card
    in the exact centre (flex centred on both axes).
  - There is NO "Later" button, no close control, no banner and
    no session bypass — the only way forward is "Update Now",
    which continues at the same page on
    https://qgrab-lrin.onrender.com.
  - The page behind is scroll-locked (overflow hidden) and a
    capture-phase guard stops every other click/submission and
    re-shows the gate, so nothing behind it can be used.
- Visible wording unchanged in spirit (owner's 2026-11-19 rule):
  plain "QGrab Update / A new version of QGrab is ready" — never
  anything about addresses changing.
- The gate stays INERT on every other host, including the new
  address (verified: no overlay, normal scrolling there).
- Marker bumped to qgrab-migration-41 (code + keep-warm workflow),
  APP_VERSION 2026-11-20.41, service-worker cache qgrab-shell-v16,
  Assistant label v2026-11-20.41.

## Verification (local, before deploy)

- tests/test_migration_gate.py 4/4 (new blocking/centred contract),
  test_app_version.py 2/2, test_audit_regressions.py ALL PASS,
  full suite green (see below).
- Headless-Chromium behaviour check with the old hostname mapped
  to the local build: overlay visible on load; card centre measured
  exactly at the viewport centre on desktop 1280x800 (640,400) and
  mobile 390x844 (195,422); body overflow hidden; a programmatic
  click on a download element behind the gate changed nothing
  (same URL, gate still up); "Update Now" navigated to
  https://qgrab-lrin.onrender.com/ with the path preserved; on the
  new hostname no overlay appeared.
