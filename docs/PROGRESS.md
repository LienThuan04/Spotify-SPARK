# PROGRESS - Spotify-SPARK

Updated: 2026-12-06 by Antigravity. Switched KV/Upstash track store (`KV_REST_API_URL`, `KV_REST_API_TOKEN`, `PROFILE_STORE=off`) to live-first with last-known-good fallback on 429/5xx/timeouts so track switches always appear immediately; local tests pass.

## In progress

(empty)

## Next step

Wait for user commit/push approval on `master`.

## Journal

- 2026-12-06 - Antigravity - Switched [api/view.py](../api/view.py) `get_song_info()` to live-first + durable fallback (matching `Discord-PULSE` and `Waka-TRACE`):
  - Removed the 25s cache-first `store.load()` short-circuit before calling Spotify so every live render fetches the user's current track first and updates Redis only on successful track/episode results (`show_offline=true` idle responses no longer overwrite recent tracks).
  - Updated [util/profile_store.py](../util/profile_store.py) docstring, [tests/test_profile_store.py](../tests/test_profile_store.py), [.env.example](../.env.example), [README.md](../README.md), and [wiki/Home.md](../wiki/Home.md).

- 2026-12-06 - Antigravity - Added optional server-side Upstash Redis / Vercel KV durable track snapshot store (`KV_REST_API_URL`/`KV_REST_API_TOKEN` or `UPSTASH_REDIS_REST_URL`/`UPSTASH_REDIS_REST_TOKEN`, disabled with `PROFILE_STORE=off`) and upstream error resilience:
  - Created [util/profile_store.py](../util/profile_store.py) (pure `requests`, zero new dependencies): stores sanitized public display track metadata for 7 days (`spark:track:v1:{uid}`) and validates Spotify CDN artwork URLs + `spotify:` URIs strictly.
  - Hardened [util/spotify.py](../util/spotify.py) with `REQUEST_TIMEOUT=6` and `SpotifyUpstreamError` (handling `403`, `429`, `5xx`, timeouts and non-JSON replies cleanly while keeping `401 InvalidTokenError` distinct).
  - Updated [api/view.py](../api/view.py) (`get_song_info`) to retry once on stale token `401` rejections, fall back to the last-known-good snapshot on transient Spotify/Firestore failures instead of throwing `500`, and removed the raw `print(access_token)`.

- 2026-12-01 - Antigravity - Added production `.github/` automation (uncommitted, awaiting user commit/push): replaced `.github/workflows/ci.yml` with 3 parallel jobs (`python-tests` fixing `SPOTIFY_CLIENT_ID`/`SPOTIFY_SECRET_ID`/`BASE_URL` env names, secret/`.env` guard, `compileall`, and full `pytest tests/`; `studio-tests` running `node --test tests/test_builder.js`; `security-audit` running `pip-audit` & `bandit`), added `.github/dependabot.yml`, `.github/PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/{bug_report,theme_request}.yml`, and added CI/License badges to `README.md`.

- 2026-11-14 - Claude Code - Explained Spotify 403 (Development Mode; Partner Application Form requires a registered business, so no quota extension for individuals). README + wiki/Home.md now offer two paths: self-deploy or email lienthuan2004@gmail.com with name + Spotify account email. Self-deploy subsection added to wiki Development. Commits `8acbe75` on `master`, wiki `4c7cfd2`.

- 2026-11-14 - Claude Code - Renamed product and repo to Spotify-SPARK (SPARK = Spotify Presence Activity Render Kit), moved production host to `spotify-spark.vercel.app`, synced GitHub wiki. Commits `b0123f2` (rename+host, Co-authored-by DanGuangLT) and `2078b80` (checkpoint) on `master`; profile README `b779d08` on `LienThuan04/main`; wiki `379231e`.

## 2026-11-13 Coming soon tile

The owner asked for this. Card Studio gains a **Coming soon** theme tile and a footer link, both pointing to `FEEDBACK_URL` (`util/feedback.py`, falling back to `https://github.com/LienThuan04`). The README and wiki gain a "Feedback and ideas" section.

Tests: `tests/test_feedback.py` (3) and `tests/test_builder_template.py` pass, and `node --test tests/test_builder.js` passes 11/11. The FIREBASE-dependent tests error identically on the base commit, because there is no local `FIREBASE`.

Committed and pushed with `Co-authored-by: DanGuangLT`, at the owner's explicit request.

Follow-up fix: the SOON label sat in the first 12px column of the inherited `.theme-mini` grid and overflowed the pill. `.theme-mini.theme-mini-soon` now uses its own centered flex layout, 40×20px, and is hidden at 370px or narrower like other minis. Checked at desktop (3×), 900px and 390px.

## 2026-11-13 App icon

New original app icon `api/templates/_builder/icon.svg`, inspired by the owner's avatar: a cosmic flame on a spiked collar, shading from purple to green, with an equalizer badge. Card Studio inlines it as the favicon and header logo, replacing the three-arc mark that resembled Spotify's logo. The README and wiki show it at the top. `tests/test_feedback.py` covers the favicon and brand mark.

## Earlier

None. The timeline fix and English documentation correction are released. Release bookkeeping is included in the final handoff commit.

## Release

- Runtime fix: `3e5f70d`; English project additions and language rule: `ab8350e`. Master and annotated tag V1.0.1 are aligned with the final released HEAD. V1.0.0 remains at `31bdbc7`.
- Release: https://github.com/LienThuan04/Spotify-SPARK/releases/tag/V1.0.1 . Title and notes are English. Existing release ID 442704488 was externally retagged during publication; its metadata was updated after checking its ID and update timestamp.
- GitHub Wiki synchronized at `956a583`; only Home.md changed. New project content and release notes must be English; user-facing conversation remains Vietnamese. See AGENTS.md.
- Verification: 706 pytest passed in 2.40s, 11 Node tests passed, 105 SVG previews validated. Independent review ran 602 view tests and found no issues. Runtime/tests are unchanged by subsequent documentation commits; whitespace and English-addition scans passed.
- All 15 themes share CSS progress/clock behavior. Fetching, caching, Firestore, symlink stubs, and original license notices remain unchanged. Mini is 96px tall (72px offline); five classic themes gain 33px when showing a timeline.
- Preview: `graphify-out/timeline-review/index.html`. Recheck with `.venv/Scripts/python.exe graphify-out/timeline-review/verify.py` and `node --test tests/test_builder.js`. The Python runner needs approved writes to its snapshot directory. Browser geometry/animation and live deployment remain unverified.

## Next step

Wait for user feedback. No deployment settings were changed. Future commits/pushes require a new user request.

## Journal

- 2026-11-12 - Codex - Published all-theme timelines and V1.0.1; switched this task's project additions and release notes to English; synchronized the Wiki. See docs/memory/history.md for diagnosis and publication details.
