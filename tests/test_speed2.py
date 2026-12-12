"""Tests for the 2026-12-12 speed pass 2 (slowest features).

Covers: negative view-count int32 unwrap, Script+Prompt cache
identity across URL shapes, Prompts reusing a cached Script,
parallel chunk transcription order/failure, direct caption
fetch, direct-stream audio fetch (smallest stream first), and
Search (Serper wired for YouTube, parallel engine chain).
Nothing touches the live network.
Run:  python -m pytest tests/test_speed2.py
  or: python tests/test_speed2.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import app as A


# ----------------------------------------------------------------
# Negative views: signed-32-bit overflow unwrap
# ----------------------------------------------------------------

def test_details_count_unwraps_int32_overflow():
    # Seen live 2026-12-12: ~2.4B TikTok views arrived negative.
    assert A._details_count(-1894967296) == 2400000000
    assert A._details_count(-1) == 4294967295
    assert A._details_count(-(2 ** 31)) == 2 ** 31


def test_details_count_normal_and_junk():
    assert A._details_count(123) == 123
    assert A._details_count("456") == 456
    assert A._details_count(0) == 0
    assert A._details_count(None) is None
    assert A._details_count(True) is None
    assert A._details_count("junk") is None
    # More negative than int32 can explain: junk, not a number.
    assert A._details_count(-(2 ** 31) - 1) is None


def test_tikwm_shaping_unwraps_counts():
    info = A._shape_tikwm_info({
        "id": "1", "title": "t", "duration": 18,
        "play_count": -1894967296, "digg_count": 50,
        "comment_count": -5,
        "author": {"unique_id": "zachking"},
        "play": "https://example.invalid/v.mp4",
    }, "https://www.tiktok.com/@zachking/video/1")
    assert info["view_count"] == 2400000000
    assert info["like_count"] == 50
    assert info["comment_count"] == 4294967291
    details = A._shape_video_details(
        info, "https://www.tiktok.com/@zachking/video/1")
    assert details["view_count"] == 2400000000


def test_tiktok_search_views_unwrapped_and_formatted():
    out = A._shape_tiktok_search_results({"videos": [{
        "video_id": "9", "title": "t", "duration": 18,
        "play_count": -1894967296,
        "author": {"unique_id": "zachking"},
    }]})
    assert out[0]["views"] == "2,400,000,000 views"


# ----------------------------------------------------------------
# Script+Prompt cache identity + cross-mode reuse
# ----------------------------------------------------------------

def test_sp_cache_key_same_video_different_url_shapes():
    k1 = A._sp_cache_key("https://youtu.be/abcDEF12345",
                         "script", "", {})
    k2 = A._sp_cache_key(
        "https://www.youtube.com/watch?v=abcDEF12345&utm_source=x",
        "script", "", {})
    k3 = A._sp_cache_key(
        "https://www.youtube.com/shorts/abcDEF12345",
        "script", "", {})
    assert k1 == k2 == k3
    t1 = A._sp_cache_key(
        "https://www.tiktok.com/@zachking/video/6768504823336815877",
        "script", "", {})
    t2 = A._sp_cache_key(
        "https://www.tiktok.com/@other/video/6768504823336815877"
        "?is_from_webapp=1", "script", "", {})
    assert t1 == t2
    # Different mode / different video still separate.
    assert k1 != A._sp_cache_key(
        "https://youtu.be/abcDEF12345", "prompts", "", {})
    assert k1 != A._sp_cache_key(
        "https://youtu.be/ZZZDEF12345", "script", "", {})


def test_prompts_reuse_cached_script_without_extraction():
    url = "https://www.tiktok.com/@x/video/1234567890"
    A._sp_cache_clear()
    A._sp_cache_put(A._sp_cache_key(url, "script", "", {}), {
        "title": "Cached Title", "lang": None, "mode": "script",
        "route": "audio", "script": "SCENE 1 — a cat flies.",
        "prompts": [], "truncated": False, "partial": False,
        "model": "m",
    })
    orig_extract = A.extract_info
    orig_gen = A._gemini_generate_prompts_from_script

    def no_extract(u):
        raise AssertionError("extraction must be skipped")

    def fake_gen(script_text):
        assert "a cat flies" in script_text
        return json.dumps({"prompts": ["PROMPT ONE"]}), "m2"

    A.extract_info = no_extract
    A._gemini_generate_prompts_from_script = fake_gen
    try:
        payload, status = A._sp_generate_payload(
            {}, url, "prompts", "")
    finally:
        A.extract_info = orig_extract
        A._gemini_generate_prompts_from_script = orig_gen
        A._sp_cache_clear()
    assert status == 200
    assert payload["prompts"] == ["PROMPT ONE"]
    assert payload["title"] == "Cached Title"
    assert payload["route"] == "script"


# ----------------------------------------------------------------
# Parallel chunk transcription
# ----------------------------------------------------------------

def test_parallel_chunks_keep_play_order():
    def slow_first(i, chunk):
        # Later chunks finish first; order must still be play order.
        time.sleep(0.05 * (3 - i))
        return f"part{i}"

    out = A._sp_transcribe_chunks_parallel(
        slow_first, ["a", "b", "c", "d"])
    assert out == ["part0", "part1", "part2", "part3"]


def test_parallel_chunks_failure_raises():
    def boom(i, chunk):
        if i == 1:
            raise A._AntLingUnavailable("down")
        return "ok"

    try:
        A._sp_transcribe_chunks_parallel(boom, ["a", "b", "c"])
    except A._AntLingUnavailable:
        pass
    else:
        raise AssertionError("expected _AntLingUnavailable")


def test_parallel_chunks_actually_concurrent():
    def nap(i, chunk):
        time.sleep(0.3)
        return "x"

    started = time.monotonic()
    A._sp_transcribe_chunks_parallel(nap, ["a", "b", "c", "d"])
    # Sequential would be 1.2 s; one parallel wave is ~0.3 s.
    assert time.monotonic() - started < 0.9


# ----------------------------------------------------------------
# Direct caption fetch + direct-stream audio fetch
# ----------------------------------------------------------------

def test_caption_direct_fetch_prefers_vtt():
    info = {"subtitles": {"en": [
        {"ext": "json3", "url": "https://example.invalid/j"},
        {"ext": "vtt", "url": "https://example.invalid/v"},
    ]}}
    seen = []

    class FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b"WEBVTT\n\n00:00.000 --> 00:01.000\nhello\n"

    orig = A.urllib.request.urlopen

    def fake_urlopen(req, timeout=None):
        seen.append(req.full_url)
        return FakeResp()

    A.urllib.request.urlopen = fake_urlopen
    try:
        vtt = A._fetch_caption_vtt_direct(info, "en")
    finally:
        A.urllib.request.urlopen = orig
    assert vtt and "hello" in vtt
    assert seen == ["https://example.invalid/v"]


def test_audio_from_info_picks_smallest_audio_stream():
    info = {"formats": [
        {"url": "https://example.invalid/hd.mp4", "vcodec": "h264",
         "acodec": "aac", "height": 1080, "filesize": 9000000},
        {"url": "https://example.invalid/sd.mp4", "vcodec": "h264",
         "acodec": "aac", "height": 360, "filesize": 2000000},
        {"url": "https://example.invalid/audio.m4a",
         "vcodec": "none", "acodec": "aac", "filesize": 500000},
        {"url": "https://example.invalid/hls.m3u8",
         "vcodec": "none", "acodec": "aac", "filesize": 100,
         "protocol": "m3u8_native"},
    ]}
    fetched = []
    orig_fetch = A._fetch_to_file
    orig_convert = A._sp_convert_to_mp3
    orig_probe = A._sp_probe_duration

    def fake_fetch(url, dest, timeout=120):
        fetched.append(url)
        with open(dest, "wb") as fh:
            fh.write(b"x" * 100)

    def fake_convert(src, mp3):
        with open(mp3, "wb") as fh:
            fh.write(b"y" * 100)
        return True

    A._fetch_to_file = fake_fetch
    A._sp_convert_to_mp3 = fake_convert
    A._sp_probe_duration = lambda path: 18.0
    try:
        got = A._sp_audio_from_info(
            "https://example.invalid/watch", info, 18)
    finally:
        A._fetch_to_file = orig_fetch
        A._sp_convert_to_mp3 = orig_convert
        A._sp_probe_duration = orig_probe
    assert got is not None
    mp3_path, tmpdir = got
    assert fetched == ["https://example.invalid/audio.m4a"]
    import shutil
    shutil.rmtree(tmpdir, ignore_errors=True)


# ----------------------------------------------------------------
# Search: Serper for YouTube + parallel chain
# ----------------------------------------------------------------

def test_serper_youtube_shaping():
    pairs = [
        ("Cats", "https://www.youtube.com/watch?v=abcDEF12345"),
        ("Short", "https://www.youtube.com/shorts/abcDEF12346"),
        ("Channel", "https://www.youtube.com/@someone"),
        ("Other", "https://example.com/watch?v=abcDEF12345"),
    ]
    out = A._shape_web_search_results("youtube", pairs)
    assert [r["id"] for r in out] == ["abcDEF12345", "abcDEF12346"]
    assert out[0]["thumbnail"].endswith(
        "/abcDEF12345/hqdefault.jpg")
    assert out[0]["embed_url"].endswith("/abcDEF12345")


def test_search_youtube_serper_first_no_invidious():
    orig_serper = A._search_serper
    orig_get = A._http_get_json
    A._search_serper = lambda platform, q: (
        [{"id": "x"}] if platform == "youtube" else [])

    def no_invidious(url, timeout=20):
        raise AssertionError("Invidious must not be consulted")

    A._http_get_json = no_invidious
    try:
        assert A._search_youtube("cats") == [{"id": "x"}]
    finally:
        A._search_serper = orig_serper
        A._http_get_json = orig_get


def test_web_chain_parallel_not_sequential():
    orig = A._http_get_text

    def slow_empty(url, headers=None, timeout=None):
        time.sleep(0.4)
        return ""

    A._http_get_text = slow_empty
    try:
        started = time.monotonic()
        out = A._run_web_chain("facebook", "cats")
        elapsed = time.monotonic() - started
    finally:
        A._http_get_text = orig
    assert out == []
    # 4 engines x 0.4 s sequential would be 1.6 s + retry;
    # parallel pass + 1 s pause + one retry is ~1.8 s worst,
    # and the pass itself must not serialise.
    assert elapsed < 2.2, elapsed


if __name__ == "__main__":
    tests = [(name, fn) for name, fn in sorted(globals().items())
             if name.startswith("test_") and callable(fn)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"PASS {name}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"FAIL {name}: {type(e).__name__}: {e}")
    sys.exit(1 if failed else 0)
