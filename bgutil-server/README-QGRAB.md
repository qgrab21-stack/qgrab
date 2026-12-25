# bgutil PO-token provider (bundled)

Source: https://github.com/Brainicism/bgutil-ytdlp-pot-provider
(tag `2.0.2`, GPL-3.0-only — see LICENSE). Only `server/src/*.ts`,
`server/deno.json` and a pruned `server/package.json` (runtime
dependencies only; devDependencies removed) are vendored here.

QGrab runs this as a localhost-only sidecar from `app.py`
(`_ensure_bgutil`): on first start it runs
`deno install --allow-scripts=npm:canvas` in this folder
(node_modules is NOT committed), then spawns
`deno run --allow-env --allow-net --allow-ffi=. --allow-read=. ../src/main.ts --port 4416`
from `node_modules/`. The yt-dlp plugin
(`bgutil-ytdlp-pot-provider==2.0.2` in requirements.txt) asks it for
PO tokens for the `mweb` YouTube client. Set
`QGRAB_POT_PROVIDER_URL` to use an external provider instead; the
bundled server then does not start. Set `QGRAB_BGUTIL=0` to disable.
