# MeowAce LowData v10 — Changelog

Scope of this release: confirmed bugs found by reading the source, plus the
low-data items that could be done safely. Nothing was tested against live
Telegram (no network, Telethon not installed in the test environment).

## Confirmed bugs and fixes

1. FloodWait on panel edits (userpanel.py, ltmpanel.py)
   Root cause: `_edit` only swallowed MessageNotModifiedError; FloodWaitError
   from inline-message edits propagated to the generic handler, which printed
   the same error on every click and kept retrying.
   Fix: all panel edits go through the new `modules/edit_guard.py`
   (per-message cooldown, per-message lock, duplicate-edit suppression, one log
   line per cooldown window). Throttled clicks answer with a wait notice.

2. Duplicate messages after a failed edit (bot_manager.replace_callback_message)
   Root cause: any exception from `edit` (including FloodWait) triggered
   delete + resend, so each rate-limited click created a new message.
   Fix: FloodWait/throttled => no edit, no delete, no send. Deleted/invalid
   message => fresh send without another delete. Other errors are logged.

3. Fixed 60s retry on FloodWait (clock.py, automeow.py)
   Fix: wait the duration Telegram requested (+1s).

4. Admin GIF toggle overridden by environment (anime_media.py)
   Root cause: `DISABLE_ANIME_GIF=1` was checked before the saved setting, so
   the admin panel could not turn GIFs on.
   Fix: `anime_gif_enabled` in bot_config.json is authoritative whenever the key
   exists. `ENABLE_ANIME_GIF=1` only sets the default when the key is absent.
   Turning GIFs on clears download cooldowns. Disabled => no download/upload.

5. Session marked active before authentication (bot_manager, multisession)
   Root cause: `active=True` was written before `start_user_client` ran, in both
   the OTP and 2FA paths.
   Fix: one completion path (`_complete_login`). `active` is written only after
   the session connects; a failed start writes `active=False`.

6. Inconsistent login metadata and stored secrets (bot_manager)
   Root cause: the OTP path stored the owner's api_id/api_hash in plaintext in
   each user record in bot_data.json (while its own comment said it did not);
   the 2FA path stored nothing. Resume depended on those per-user fields.
   Fix: login metadata is stored identically in both paths; api_id/api_hash are
   not stored per user; resume and login use the owner API from bot_config.json.
   Old records are still read as a fallback when owner credentials are missing.

7. Invalid sessions stayed "active" across restarts (multisession)
   Fix: when resume reports an unauthorized session, the record becomes
   `active=False`. Transient network failures do not change the flag.
   Subscription expiry logout also sets `active=False`.

8. Two connections for one session (multisession.start_user_client)
   Fix: per-user start lock; a stale disconnected client is cleaned up before
   reconnecting.

9. Persian command handler responded in other people's chats (main.py)
   Root cause: the single-session `^\.` handler had no `outgoing=True`, so any
   incoming message starting with "." that matched the table got a reply.
   Fix: `outgoing=True`.

10. Extras commands did nothing; unknown dot-text got an auto-reply (multisession.py)
    Root cause: `extras.handle_command` was never called, so `.پاسخ`, `.منشی`,
    `.واکنش`, `.خوشامد`, `.حساب`, `.اکشن`, `.بایوساعت`, `.آنلاین`, `.ضدحذف`,
    `.ضدویرایش`, `.قفلپیوی` were never dispatched. Every other text starting
    with "." got "❓ ناشناخته" sent into the chat.
    Fix: extras commands are routed; unknown dot-text is ignored silently.

11. Stay-online / bio-clock not restarted after restart (multisession.py)
    Root cause: `resume_extras` was never called.
    Fix: called on each session start. When ENABLE_BG_LOOPS is off, the flags
    are set to off (as the function already intended) so the panel is accurate.

12. Diamond migration could delete balances (multisession.load_bot_data)
    Root cause: legacy diamond fields were removed even when the backup write
    failed, causing data loss.
    Fix: migration removed. Legacy keys stay in bot_data.json untouched. No
    backup is created and nothing reads those keys.

13. Lock created at import time (multisession.py)
    Root cause: `asyncio.Lock()` at module import binds to the wrong event loop on
    Python 3.8/3.9 (README says 3.8+).
    Fix: created lazily on first use.

14. Misleading login instructions (bot_manager.py)
    Claim removed: that copy-pasting an English code without spaces makes Telegram
    invalidate it. I could not verify this, and the bot itself keeps only the digits
    of whatever is sent, so spacing has no effect on the bot's parsing. The text now
    says spaces, dashes and Persian digits are fine, and warns not to share the code
    or forward the Telegram code message.

15. Re-read of settings JSON on every incoming message (utils.py)
    Fix: mtime/size-validated cache with copy-on-read; cache is cleared on save.

16. Missing install files (install.sh referenced them)
    Added requirements.txt (telethon, python-socks, PySocks), login.py (single-session
    login used by install.sh), and config.example.json (read by main.py).

## Modified files
bot_manager.py, multisession.py, main.py, README.md,
modules/utils.py, modules/anime_media.py, modules/userpanel.py,
modules/ltmpanel.py, modules/clock.py, modules/automeow.py

## New files
modules/edit_guard.py, requirements.txt, login.py, config.example.json,
CHANGELOG-v10.md, tests/support.py, tests/test_regressions.py, tests/__init__.py

## Removed / deprecated
- Diamond migration in load_bot_data (see 12).
- Auto "❓ ناشناخته" reply for unknown dot-text (see 10).
- Per-user api_id/api_hash writes to bot_data.json (see 6).
- Duplicate `get_owner_api` in bot_manager (now imported from multisession).

## Known remaining issues (not fixed)
- Inline GIF (ltmpanel.make_result) is uploaded again on every inline query.
- Inline panel GIF edits re-upload the local file when the section changes;
  reuse only happens for bot-sent messages.
- Single-session mode (main.py) does not attach the extras feature set.
- ltmpanel.py imports modules.userpanel through sys.modules (fragile import order).
- Telegram's real behaviour for FloodWait, edit_guard timing, and reusing a
  Telethon Document object as send_file/edit input has NOT been verified live.
- autofish.py / autofridge.py: state machines were checked for structure only;
  no behaviour or timing was changed.
- README mentions setup.sh for curl install; it is not in this archive.
- requirements.txt version ranges were not checked against a Termux install.
