"""Tests for the 2026-12-13 final pass (research-driven speed +
honesty fixes). Nothing touches the live network.
Run: python tests/test_final_pass.py  (or pytest)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import app as A  # noqa: E402

REPO = os.path.join(os.path.dirname(__file__), "..")


def _read(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as f:
        return f.read()


def test_ytdlp_js_runtime_and_fragments():
    assert A.YDL_OPTS["js_runtimes"] == {"node": {}}
    assert A.YDL_OPTS["concurrent_fragment_downloads"] == 4
    # Fail-fast behaviour from the speed pass is untouched.
    assert A.YDL_OPTS["socket_timeout"] == 12
    assert A.YDL_OPTS["extractor_retries"] == 1


def test_dockerfile_has_node22_and_requirements_ejs():
    docker = _read("deploy/Dockerfile")
    assert "FROM node:22-bookworm-slim AS node" in docker
    assert "COPY --from=node /usr/local/bin/node" in docker
    assert "yt-dlp[default]==" in _read("requirements.txt")


def test_youtube_cascade_default_and_env_override():
    os.environ.pop("QGRAB_YT_PLAYER_CLIENTS", None)
    assert A._youtube_client_cascade() == [None, "android_vr",
                                           "tv_downgraded"]
    os.environ["QGRAB_YT_PLAYER_CLIENTS"] = "default,mweb"
    try:
        assert A._youtube_client_cascade() == [None, "mweb"]
        plan = A._attempt_plan("https://www.youtube.com/watch?v=x")
        assert [s["client"] for s in plan] == [None, "mweb"]
    finally:
        os.environ.pop("QGRAB_YT_PLAYER_CLIENTS", None)


def test_gemini_fallback_is_flash_lite():
    assert A.SP_MODEL_CHAIN[0] == "gemini-3.5-flash"
    assert A.SP_MODEL_CHAIN[1] == "gemini-3.5-flash-lite"


def test_vimeo_dailymotion_honesty():
    for key in ("vimeo", "dailymotion"):
        assert "currently unavailable" in A.PLATFORM_PAGES[key]["tagline"], key
    client = A.app.test_client()
    home = client.get("/").get_data(as_text=True)
    assert "Reddit, Vimeo and Dailymotion downloads are " \
           "currently unavailable" in home
    assert "Vimeo *" in home and "Dailymotion *" in home


def test_keep_warm_window_and_no_qrledger():
    wf = _read(".github/workflows/keep-warm.yml")
    assert 'cron: "*/10 0-19 * * *"' in wf
    assert "qrledger" not in wf.lower().replace(
        "qrledger is deliberately not pinged", "").replace(
        "headroom for qrledger", "").replace(
        "qrledger (same workspace)", "")


def test_paste_prefetch_present():
    home = A.app.test_client().get("/").get_data(as_text=True)
    assert "Paste-prefetch" in home
    assert "prefetch.promise" in home


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items())
           if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in fns:
        try:
            fn()
            print(f"PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"FAIL {fn.__name__}: {e!r}")
    print(f"\n{len(fns) - failed}/{len(fns)} passed")
    sys.exit(1 if failed else 0)
