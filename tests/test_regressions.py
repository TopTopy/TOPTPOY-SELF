# -*- coding: utf-8 -*-
"""تست‌های رگرسیون برای اصلاحات v10 (بدون اتصال واقعی به تلگرام)."""
import asyncio
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
import unittest
from unittest import mock

from tests import support  # noqa: F401  (نصب stub تلتون قبل از import ماژول‌ها)
from tests.support import FloodWaitError, PROJECT_ROOT
_errs = sys.modules["telethon.errors"]
MessageNotModifiedError = _errs.MessageNotModifiedError
MessageIdInvalidError = _errs.MessageIdInvalidError

from modules import edit_guard as eg
from modules import utils
from modules import anime_media
from modules import extras


def _reset_edit_guard():
    """وضعیت ماژول edit_guard بین تست‌ها پاک می‌شود تا کلیدهای مشترک روی هم اثر نگذارند."""
    eg._cooldown_until.clear()
    eg._last_signature.clear()
    eg._locks.clear()
    eg._announced_until.clear()
    eg._last_seen.clear()


class _Workdir(unittest.IsolatedAsyncioTestCase):
    """هر تست در یک پوشه‌ی موقت اجرا می‌شود چون ماژول‌ها مسیرهای نسبی (settings/, bot_config.json) دارند."""

    def setUp(self):
        self._old_cwd = os.getcwd()
        self.tmp = tempfile.mkdtemp(prefix="meowace-test-")
        os.chdir(self.tmp)
        _reset_edit_guard()

    def tearDown(self):
        os.chdir(self._old_cwd)
        shutil.rmtree(self.tmp, ignore_errors=True)


class FakeEvent:
    """شبیه‌ساز CallbackQuery.Event با متدهای edit/answer/delete ناهمگام."""

    def __init__(self, chat_id=10, message_id=20, sender_id=30, inline_msg_id=None):
        self.chat_id = chat_id
        self.message_id = message_id
        self.sender_id = sender_id
        self.query = mock.Mock()
        self.query.msg_id = inline_msg_id if inline_msg_id is not None else message_id
        self.edit = mock.AsyncMock(return_value=mock.Mock(id=message_id))
        self.answer = mock.AsyncMock()
        self.delete = mock.AsyncMock()


class FreshUserMessageConcurrencyTests(_Workdir):

    async def test_concurrent_fresh_messages_replace_in_order(self):
        import bot_manager
        uid = 8181
        bot_manager._last_bot_message_ids.pop(uid, None)
        bot_manager._fresh_message_locks.pop(uid, None)

        first_send_started = asyncio.Event()
        release_first_send = asyncio.Event()
        deleted = []
        sent = []

        async def delete_messages(user_id, message_id):
            deleted.append((user_id, message_id))

        async def send_message(user_id, message, **kwargs):
            sent.append(message)
            if message == "اولی":
                first_send_started.set()
                await release_first_send.wait()
                return mock.Mock(id=101)
            return mock.Mock(id=102)

        bot = mock.Mock()
        bot.delete_messages = mock.AsyncMock(side_effect=delete_messages)
        bot.send_message = mock.AsyncMock(side_effect=send_message)

        first = asyncio.create_task(bot_manager.send_fresh_user_message(bot, uid, "اولی"))
        await first_send_started.wait()
        second = asyncio.create_task(bot_manager.send_fresh_user_message(bot, uid, "دومی"))
        await asyncio.sleep(0)
        self.assertEqual(sent, ["اولی"], "ارسال دوم باید تا پایان جایگزینی اول منتظر بماند")

        release_first_send.set()
        await asyncio.gather(first, second)

        self.assertEqual(sent, ["اولی", "دومی"])
        self.assertEqual(deleted, [(uid, 101)])
        self.assertEqual(bot_manager._last_bot_message_ids[uid], 102)


# ───────────────────────── edit_guard (FloodWait / تکرار ویرایش) ─────────────────────────
class EditGuardTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        _reset_edit_guard()

    async def test_flood_sets_cooldown_and_blocks_next_edit_without_calling_telegram(self):
        key = ("message", "t1", 1)
        calls = []

        async def edit_flood():
            calls.append("flood")
            raise FloodWaitError(seconds=30)

        async def edit_ok():
            calls.append("ok")
            return "done"

        status, wait = await eg.guarded_edit(key, edit_flood, sig="s1", tag="test")
        self.assertEqual(status, eg.FLOOD)
        self.assertGreaterEqual(wait, 30)
        status2, remaining = await eg.guarded_edit(key, edit_ok, sig="s2")
        self.assertEqual(status2, eg.THROTTLED)
        self.assertGreater(remaining, 0)
        self.assertEqual(calls, ["flood"], "هنگام انتظار FloodWait، ویرایش دوباره نباید به تلگرام برسد")

    async def test_identical_signature_is_skipped(self):
        key = ("message", "t2", 1)
        calls = []

        async def edit():
            calls.append(1)
            return "ok"

        self.assertEqual((await eg.guarded_edit(key, edit, sig="same"))[0], eg.OK)
        self.assertEqual((await eg.guarded_edit(key, edit, sig="same"))[0], eg.UNCHANGED)
        self.assertEqual(len(calls), 1)

    async def test_message_not_modified_is_not_an_error(self):
        async def edit():
            raise MessageNotModifiedError("same")

        status, info = await eg.guarded_edit(("message", "t3", 1), edit, sig="x")
        self.assertEqual(status, eg.UNCHANGED)
        self.assertIsNone(info)


    async def test_tracking_state_is_bounded(self):
        old_limit = eg._MAX_TRACKED
        eg._MAX_TRACKED = 3
        try:
            for i in range(10):
                async def edit():
                    return i
                status, _ = await eg.guarded_edit(("message", "bounded", i), edit, sig=str(i))
                self.assertEqual(status, eg.OK)
            self.assertLessEqual(len(eg._last_seen), 3)
            self.assertLessEqual(len(eg._last_signature), 3)
            self.assertLessEqual(len(eg._locks), 3)
        finally:
            eg._MAX_TRACKED = old_limit

    async def test_unexpected_error_is_returned_not_swallowed(self):
        async def edit():
            raise ValueError("boom")

        status, info = await eg.guarded_edit(("message", "t4", 1), edit, sig="x")
        self.assertEqual(status, eg.ERROR)
        self.assertIsInstance(info, ValueError)

    async def test_concurrent_edits_on_same_message_are_serialized(self):
        key = ("message", "t5", 1)
        started = []

        async def slow_flood():
            started.append("first")
            await asyncio.sleep(0.01)
            raise FloodWaitError(seconds=20)

        async def second():
            started.append("second")
            return "ok"

        results = await asyncio.gather(
            eg.guarded_edit(key, slow_flood, sig="a"),
            eg.guarded_edit(key, second, sig="b"),
        )
        statuses = sorted(r[0] for r in results)
        self.assertEqual(statuses, sorted([eg.FLOOD, eg.THROTTLED]))
        self.assertEqual(started, ["first"])

    def test_inline_and_regular_message_keys_differ(self):
        class InlineId:  # شبیه InputBotInlineMessageID (غیر int)
            def __repr__(self):
                return "InlineId(dc=2,id=9)"

        inline_ev = FakeEvent(inline_msg_id=InlineId())
        regular_ev = FakeEvent(chat_id=10, message_id=20)
        self.assertEqual(eg.edit_key_for_event(inline_ev)[0], "inline")
        self.assertEqual(eg.edit_key_for_event(regular_ev), ("message", 10, 20))

    async def test_edit_callback_passes_media_and_buttons(self):
        ev = FakeEvent()
        status, _ = await eg.edit_callback(ev, "متن", buttons=["b"], file="x.gif", tag="t")
        self.assertEqual(status, eg.OK)
        ev.edit.assert_awaited_once()
        args, kwargs = ev.edit.call_args
        self.assertEqual(args[0], "متن")
        self.assertEqual(kwargs["file"], "x.gif")
        self.assertEqual(kwargs["buttons"], ["b"])


# ───────────────────────── bot_manager.replace_callback_message ─────────────────────────
class BotManagerMenuStateTests(_Workdir):

    def test_stale_persisted_active_flag_does_not_show_stop_button(self):
        import bot_manager
        uid = 909
        bot_manager.active_user_clients.pop(uid, None)
        buttons = bot_manager.get_main_menu_buttons(
            uid,
            {"admin_id": 1, "mode": "private"},
            {"users": {str(uid): {"active": True}}},
        )
        labels = [button[1] for row in buttons for button in row]
        self.assertIn("🔐 ورود / شروع حساب", labels)
        self.assertNotIn("🛑 خروج / توقف سشن", labels)


class ReplaceCallbackMessageTests(_Workdir):

    def setUp(self):
        super().setUp()
        import bot_manager
        self.bm = bot_manager
        self.bot = mock.Mock()
        self.bot.send_message = mock.AsyncMock(return_value=mock.Mock(id=99))
        self.bot.send_file = mock.AsyncMock(return_value=mock.Mock(id=98))

    async def test_flood_does_not_delete_or_resend(self):
        ev = FakeEvent()
        ev.edit.side_effect = FloodWaitError(seconds=40)
        await self.bm.replace_callback_message(ev, self.bot, "متن جدید", buttons=[])
        ev.delete.assert_not_awaited()
        self.bot.send_message.assert_not_awaited()
        self.bot.send_file.assert_not_awaited()
        ev.answer.assert_awaited()
        self.assertIn("⏳", ev.answer.call_args[0][0])

    async def test_throttled_while_waiting_does_not_retry_edit(self):
        ev = FakeEvent()
        ev.edit.side_effect = FloodWaitError(seconds=40)
        await self.bm.replace_callback_message(ev, self.bot, "a", buttons=[])
        ev2 = FakeEvent()  # همان پیام؛ کلیدش مثل ev است
        ev2.edit = mock.AsyncMock()
        await self.bm.replace_callback_message(ev2, self.bot, "b", buttons=[])
        ev2.edit.assert_not_awaited()
        self.bot.send_message.assert_not_awaited()

    async def test_deleted_message_sends_fresh_without_deleting_again(self):
        ev = FakeEvent()
        ev.edit.side_effect = MessageIdInvalidError("gone")
        await self.bm.replace_callback_message(ev, self.bot, "تازه", buttons=[])
        ev.delete.assert_not_awaited()
        self.bot.send_message.assert_awaited_once()

    async def test_unexpected_error_falls_back_to_fresh_message(self):
        ev = FakeEvent()
        ev.edit.side_effect = RuntimeError("network")
        await self.bm.replace_callback_message(ev, self.bot, "تازه", buttons=[])
        ev.delete.assert_awaited_once()
        self.bot.send_message.assert_awaited_once()

    async def test_unchanged_edit_sends_nothing(self):
        ev = FakeEvent()
        ev.edit.side_effect = MessageNotModifiedError("same")
        await self.bm.replace_callback_message(ev, self.bot, "یکسان", buttons=[])
        self.bot.send_message.assert_not_awaited()
        ev.delete.assert_not_awaited()


# ───────────────────────── Login: one completion path, active only after success ─────────────────────────
class _FakeMe:
    first_name = "Ali"
    username = "ali"


class LoginActivationTests(_Workdir):

    def setUp(self):
        super().setUp()
        import bot_manager
        import multisession
        self.bm = bot_manager
        self.ms = multisession
        self.multisession_mod = multisession
        with open("bot_config.json", "w", encoding="utf-8") as f:
            json.dump({"bot_token": "T", "admin_id": 1, "bot_api_id": 111,
                       "bot_api_hash": "OWNERHASH", "mode": "public", "public_type": "free"}, f)
        self.bot = mock.Mock()
        self.bot.send_message = mock.AsyncMock(return_value=mock.Mock(id=5))
        self.send = mock.AsyncMock(return_value=mock.Mock(id=5))
        self.patches = [
            mock.patch.object(bot_manager, "send_fresh_user_message", self.send),
            mock.patch.object(bot_manager, "cleanup_user_login_state", mock.AsyncMock(return_value=None)),
            mock.patch.object(bot_manager, "get_proxy_kwargs", mock.Mock(return_value={})),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        super().tearDown()

    def _state(self):
        temp = mock.Mock()
        temp.get_me = mock.AsyncMock(return_value=_FakeMe())
        temp.disconnect = mock.AsyncMock()
        return {"temp_client": temp, "phone": "+15550001111", "step": "ENTER_OTP",
                "device_model": "PC 64bit", "system_version": "Windows 11",
                "app_version": "5.4.1", "lang_code": "en", "system_lang_code": "en"}

    def _user_record(self, uid=77):
        return self.ms.load_bot_data()["users"].get(str(uid), {})

    async def test_failed_start_never_marks_session_active(self):
        with mock.patch.object(self.bm, "start_user_client",
                               mock.AsyncMock(return_value=(False, "سشن معتبر نیست"))):
            await self.bm._complete_login(self.bot, 77, self._state(), {})
        rec = self._user_record()
        self.assertFalse(rec.get("active", False))
        self.assertNotIn("phone", rec, "اطلاعات ورود ناموفق نباید جایگزین اطلاعات قبلی شود")

    async def test_successful_start_marks_active(self):
        with mock.patch.object(self.bm, "start_user_client",
                               mock.AsyncMock(return_value=(True, "ok"))):
            await self.bm._complete_login(self.bot, 77, self._state(), {})
        self.assertTrue(self._user_record().get("active"))

    async def test_login_never_stores_api_credentials_per_user(self):
        for via_2fa in (False, True):
            with mock.patch.object(self.bm, "start_user_client",
                                   mock.AsyncMock(return_value=(True, "ok"))):
                await self.bm._complete_login(self.bot, 77, self._state(), {}, via_2fa=via_2fa)
            rec = self._user_record()
            self.assertNotIn("api_id", rec)
            self.assertNotIn("api_hash", rec)

    async def test_both_paths_use_owner_api_for_start(self):
        start = mock.AsyncMock(return_value=(True, "ok"))
        with mock.patch.object(self.bm, "start_user_client", start):
            await self.bm._complete_login(self.bot, 77, self._state(), {}, via_2fa=True)
        args = start.call_args[0]
        self.assertEqual(args[1], 111)
        self.assertEqual(args[2], "OWNERHASH")

    async def test_otp_requiring_2fa_moves_to_2fa_step_without_activation(self):
        errors = sys.modules["telethon.errors"]
        state = self._state()
        state["temp_client"].sign_in = mock.AsyncMock(side_effect=errors.SessionPasswordNeededError("2fa"))
        await self.bm.process_otp_sign_in(mock.Mock(), 77, "12345", state, {}, self.bot)
        self.assertEqual(state["step"], "ENTER_2FA")
        self.assertFalse(self._user_record().get("active", False))

    async def test_invalid_otp_shows_help_without_activation(self):
        errors = sys.modules["telethon.errors"]
        state = self._state()
        state["temp_client"].sign_in = mock.AsyncMock(side_effect=errors.PhoneCodeInvalidError("bad"))
        await self.bm.process_otp_sign_in(mock.Mock(), 77, "11111", state, {}, self.bot)
        sent_text = self.send.call_args[0][2]
        self.assertIn("راهنمای وارد کردن کد", sent_text)
        self.assertFalse(self._user_record().get("active", False))

    def test_help_text_no_longer_claims_copy_paste_invalidates_code(self):
        text = self.bm.OTP_HELP_TEXT
        self.assertNotIn("باطل", text)
        self.assertNotIn("فاش", text)
        self.assertIn("فاصله", text)

    def test_source_marks_active_only_after_successful_start(self):
        with open(os.path.join(PROJECT_ROOT, "bot_manager.py"), encoding="utf-8") as fh:
            src = fh.read()
        completion = src[src.index("async def _complete_login"):src.index("async def process_otp_sign_in")]
        self.assertLess(completion.index("start_user_client("), completion.index('["active"] = True'))
        self.assertLess(completion.index("if not success:"), completion.index('["active"] = True'))


class StagedLoginSessionTests(_Workdir):

    def setUp(self):
        super().setUp()
        import bot_manager
        import multisession
        self.bm = bot_manager
        self.ms = multisession
        os.makedirs("sessions", exist_ok=True)

    def test_promote_preserves_previous_session_for_rollback(self):
        uid = 7788
        final_path = Path(self.ms.get_session_filepath(uid))
        final_path.parent.mkdir(parents=True, exist_ok=True)
        final_path.write_bytes(b"old-session")
        prefix = os.path.join("sessions", "session_7788_login_test")
        Path(prefix + ".session").write_bytes(b"new-session")

        backup = self.bm._promote_login_session(uid, {"login_session_prefix": prefix})

        self.assertEqual(final_path.read_bytes(), b"new-session")
        self.assertIsNotNone(backup)
        self.assertEqual(Path(backup).read_bytes(), b"old-session")

        self.bm._rollback_login_session(uid, backup)
        self.assertEqual(final_path.read_bytes(), b"old-session")

    def test_rollback_without_previous_session_removes_failed_new_session(self):
        uid = 7789
        final_path = Path(self.ms.get_session_filepath(uid))
        prefix = os.path.join("sessions", "session_7789_login_test")
        Path(prefix + ".session").write_bytes(b"new-session")

        backup = self.bm._promote_login_session(uid, {"login_session_prefix": prefix})
        self.assertIsNone(backup)
        self.assertEqual(final_path.read_bytes(), b"new-session")

        self.bm._rollback_login_session(uid, backup)
        self.assertFalse(final_path.exists())

    async def test_cleanup_removes_temporary_session_and_disconnects(self):
        uid = 7790
        prefix = os.path.join("sessions", "session_7790_login_test")
        Path(prefix + ".session").write_bytes(b"temporary")
        client = mock.Mock()
        client.disconnect = mock.AsyncMock()
        self.bm.user_login_states[uid] = {
            "temp_client": client,
            "login_session_prefix": prefix,
        }

        await self.bm.cleanup_user_login_state(uid)

        client.disconnect.assert_awaited_once()
        self.assertFalse(Path(prefix + ".session").exists())
        self.assertNotIn(uid, self.bm.user_login_states)

    async def test_janitor_expires_phone_step_even_without_temp_client(self):
        uid = 7791
        prefix = os.path.join("sessions", "session_7791_login_test")
        Path(prefix + ".session").write_bytes(b"stale")
        self.bm.user_login_states[uid] = {
            "step": "ENTER_PHONE",
            "created_at": 100,
            "login_session_prefix": prefix,
        }

        expired = await self.bm.cleanup_expired_login_states(now=401)

        self.assertEqual(expired, [uid])
        self.assertNotIn(uid, self.bm.user_login_states)
        self.assertFalse(Path(prefix + ".session").exists())

    async def test_janitor_does_not_expire_receipt_workflow(self):
        uid = 7792
        self.bm.user_login_states[uid] = {
            "step": "AWAITING_RECEIPT",
            "created_at": 100,
        }

        expired = await self.bm.cleanup_expired_login_states(now=10000)

        self.assertEqual(expired, [])
        self.assertIn(uid, self.bm.user_login_states)
        self.bm.user_login_states.pop(uid, None)


class ContactLookupSafetyTests(unittest.IsolatedAsyncioTestCase):
    async def test_contact_lookup_failure_is_unknown_not_non_contact(self):
        client = mock.AsyncMock()
        client.side_effect = RuntimeError("network unavailable")
        cache = {"ids": set(), "ts": 0.0}
        result = await extras._lookup_contact_status(client, cache, 123)
        self.assertIsNone(result)
        self.assertGreater(cache["ts"], 0)

    async def test_contact_lookup_returns_membership_after_success(self):
        client = mock.AsyncMock(return_value=mock.Mock(users=[mock.Mock(id=123)]))
        cache = {"ids": set(), "ts": 0.0}
        self.assertTrue(await extras._lookup_contact_status(client, cache, 123))
        self.assertFalse(await extras._lookup_contact_status(client, cache, 456))


# ───────────────────────── Diamond cleanup: legacy data is kept, nothing created ─────────────────────────
class LegacyDiamondDataTests(_Workdir):

    def test_load_does_not_strip_or_back_up_legacy_diamond_data(self):
        import multisession
        legacy = {
            "users": {"5": {"first_name": "A", "diamonds": 40}},
            "whitelist": [], "pending_payments": {},
            "diamond_requests": {"r1": {"user_id": 5}},
        }
        with open("bot_data.json", "w", encoding="utf-8") as f:
            json.dump(legacy, f)
        with open("bot_data.json", "rb") as fh:
            before = fh.read()

        data = multisession.load_bot_data()

        self.assertEqual(data["users"]["5"]["diamonds"], 40)
        self.assertIn("diamond_requests", data)
        with open("bot_data.json", "rb") as fh:
            self.assertEqual(fh.read(), before, "فایل نباید بازنویسی شود")
        self.assertFalse(os.path.exists("bot_data.diamonds_backup.json"))

    def test_no_diamond_logic_left_in_code_paths(self):
        with open(os.path.join(PROJECT_ROOT, "multisession.py"), encoding="utf-8") as fh:
            src = fh.read()
        self.assertNotIn("diamonds_backup", src)
        self.assertNotIn('"diamonds"] = ', src)


# ───────────────────────── GIF setting: admin wins, env only sets default ─────────────────────────
class GifSettingTests(_Workdir):

    def _write_cfg(self, data):
        with open("bot_config.json", "w", encoding="utf-8") as f:
            json.dump(data, f)

    def test_admin_off_wins_over_enable_env(self):
        self._write_cfg({"anime_gif_enabled": False})
        with mock.patch.dict(os.environ, {"ENABLE_ANIME_GIF": "1", "DISABLE_ANIME_GIF": "0"}):
            self.assertFalse(anime_media.gifs_enabled())

    def test_admin_on_wins_over_disable_env(self):
        self._write_cfg({"anime_gif_enabled": True})
        with mock.patch.dict(os.environ, {"DISABLE_ANIME_GIF": "1"}):
            self.assertTrue(anime_media.gifs_enabled())

    def test_env_only_sets_default_when_key_missing(self):
        self._write_cfg({"mode": "private"})
        with mock.patch.dict(os.environ, {"ENABLE_ANIME_GIF": "1"}):
            self.assertTrue(anime_media.gifs_enabled())
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("ENABLE_ANIME_GIF", None)
            self.assertFalse(anime_media.gifs_enabled())

    def test_disabled_never_downloads(self):
        self._write_cfg({"anime_gif_enabled": False})
        with mock.patch.object(anime_media, "_download_gif") as dl:
            result = asyncio.run(anime_media.get_media("welcome"))
        self.assertIsNone(result)
        dl.assert_not_called()

    def test_disabled_media_for_send_is_none_even_with_cached_reference(self):
        self._write_cfg({"anime_gif_enabled": False})
        anime_media._TG_MEDIA["welcome"] = object()
        try:
            self.assertIsNone(asyncio.run(anime_media.media_for_send("welcome")))
        finally:
            anime_media._TG_MEDIA.pop("welcome", None)

    def test_reset_failures_allows_immediate_retry(self):
        anime_media._FAIL_UNTIL["welcome"] = 10**12
        anime_media.reset_failures()
        self.assertNotIn("welcome", anime_media._FAIL_UNTIL)


# ───────────────────────── JSON settings cache ─────────────────────────
class JsonCacheTests(_Workdir):

    def test_save_invalidates_cache_and_returns_isolated_copies(self):
        utils.save_json_setting("demo.json", {"a": 1})
        first = utils.load_json_setting("demo.json", default={})
        first["a"] = 999  # تغییر نسخه‌ی برگشتی نباید کش را خراب کند
        self.assertEqual(utils.load_json_setting("demo.json", default={}), {"a": 1})
        utils.save_json_setting("demo.json", {"a": 2, "b": "longer"})
        self.assertEqual(utils.load_json_setting("demo.json", default={}), {"a": 2, "b": "longer"})

    def test_external_edit_is_picked_up(self):
        utils.save_json_setting("ext.json", {"v": 1})
        self.assertEqual(utils.load_json_setting("ext.json", default={})["v"], 1)
        path = os.path.join("settings", "ext.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write('{"v": 22222}')
        self.assertEqual(utils.load_json_setting("ext.json", default={})["v"], 22222)

    def test_missing_file_returns_default(self):
        self.assertEqual(utils.load_json_setting("nope.json", default={"x": 1}), {"x": 1})
        self.assertEqual(utils.load_json_setting("nope2.json"), {})


# ───────────────────────── Restart recovery: invalid sessions become inactive ─────────────────────────
class ResumeRecoveryTests(_Workdir):

    def setUp(self):
        super().setUp()
        import multisession
        self.ms = multisession
        os.makedirs("sessions", exist_ok=True)
        with open("bot_config.json", "w", encoding="utf-8") as f:
            json.dump({"bot_token": "T", "admin_id": 1, "bot_api_id": 111,
                       "bot_api_hash": "OWNERHASH", "mode": "public", "public_type": "free"}, f)
        self.session_path = os.path.join("sessions", "session_77.session")
        with open(self.session_path, "w", encoding="utf-8") as f:
            f.write("x")
        with open("bot_data.json", "w", encoding="utf-8") as f:
            json.dump({"users": {"77": {"phone": "+1555", "active": True}},
                       "whitelist": [], "pending_payments": {}}, f)

    async def test_unauthorized_session_is_marked_inactive_on_resume(self):
        async def fake_start(user_id, *a, **k):
            self.ms.last_start_failure[user_id] = "unauthorized"
            return False, "سشن شما معتبر نیست"

        with mock.patch.object(self.ms, "start_user_client", mock.AsyncMock(side_effect=fake_start)):
            await self.ms.resume_all_sessions({})
        self.assertFalse(self.ms.load_bot_data()["users"]["77"]["active"])

    async def test_transient_failure_keeps_session_active(self):
        async def fake_start(user_id, *a, **k):
            return False, "timeout در اتصال"  # خطای موقت؛ failure kind ثبت نمی‌شود

        with mock.patch.object(self.ms, "start_user_client", mock.AsyncMock(side_effect=fake_start)):
            await self.ms.resume_all_sessions({})
        self.assertTrue(self.ms.load_bot_data()["users"]["77"]["active"])

    async def test_missing_session_file_marks_user_inactive(self):
        os.remove(self.session_path)
        with mock.patch.object(self.ms.asyncio, "sleep", new=mock.AsyncMock()):
            await self.ms.resume_all_sessions({})
        self.assertFalse(self.ms.load_bot_data()["users"]["77"]["active"])

    async def test_resume_uses_owner_api_even_without_stored_credentials(self):
        seen = {}

        async def fake_start(user_id, api_id, api_hash, *a, **k):
            seen["api"] = (api_id, api_hash)
            return True, "ok"

        with mock.patch.object(self.ms, "start_user_client", mock.AsyncMock(side_effect=fake_start)):
            await self.ms.resume_all_sessions({})
        self.assertEqual(seen["api"], (111, "OWNERHASH"))

    def test_corrupt_bot_data_is_preserved_and_never_replaced_with_empty_defaults(self):
        damaged = b'{"users": '
        with open("bot_data.json", "wb") as f:
            f.write(damaged)

        with self.assertRaisesRegex(RuntimeError, "فایل bot_data.json"):
            self.ms.load_bot_data()

        with open("bot_data.json", "rb") as f:
            self.assertEqual(f.read(), damaged)

    def test_invalid_bot_data_schema_is_rejected(self):
        with open("bot_data.json", "w", encoding="utf-8") as f:
            json.dump({"users": [], "whitelist": [], "pending_payments": {}}, f)

        with self.assertRaisesRegex(RuntimeError, "users"):
            self.ms.load_bot_data()


# ───────────────────────── Main config preservation ─────────────────────────
class MainConfigPreservationTests(_Workdir):

    def setUp(self):
        super().setUp()
        import main
        self.main = main
        self._old_config_file = main.CONFIG_FILE
        self._old_example_file = main.EXAMPLE_CONFIG_FILE
        main.CONFIG_FILE = "config.json"
        main.EXAMPLE_CONFIG_FILE = "config.example.json"
        with open("bot_config.json", "w", encoding="utf-8") as f:
            json.dump({"bot_token": "real-token"}, f)

    def tearDown(self):
        self.main.CONFIG_FILE = self._old_config_file
        self.main.EXAMPLE_CONFIG_FILE = self._old_example_file
        super().tearDown()

    def test_corrupt_single_session_config_is_preserved(self):
        damaged = b'{"api_id": 123'
        with open("config.json", "wb") as f:
            f.write(damaged)
        with self.assertRaises(SystemExit):
            self.main.read_config()
        with open("config.json", "rb") as f:
            self.assertEqual(f.read(), damaged)

    def test_valid_config_fields_are_preserved_when_enabling_multisession(self):
        original = {"api_id": 123456, "api_hash": "KEEP_ME", "custom": {"x": 1}}
        with open("config.json", "w", encoding="utf-8") as f:
            json.dump(original, f)
        result = self.main.read_config()
        self.assertTrue(result["multi_session"])
        self.assertEqual(result["api_id"], original["api_id"])
        self.assertEqual(result["api_hash"], original["api_hash"])
        self.assertEqual(result["custom"], original["custom"])

    def test_non_object_config_is_rejected_without_overwrite(self):
        original = b'[1, 2, 3]'
        with open("config.json", "wb") as f:
            f.write(original)
        with self.assertRaises(SystemExit):
            self.main.read_config()
        with open("config.json", "rb") as f:
            self.assertEqual(f.read(), original)


# ───────────────────────── Static checks on wiring ─────────────────────────
class WiringTests(unittest.TestCase):

    def _read(self, rel):
        with open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8") as f:
            return f.read()

    def test_single_session_persian_handler_is_outgoing_only(self):
        self.assertIn("pattern=r'^\\.', outgoing=True", self._read("main.py"))

    def test_no_auto_unknown_reply_into_chats(self):
        # پاسخ خودکار «ناشناخته» در چت‌ها نباید وجود داشته باشد (کامنت‌ها مجازند)
        self.assertNotIn('respond("❓', self._read("multisession.py"))
        self.assertNotIn("❓ **ناشناخته**", self._read("multisession.py"))

    def test_extras_commands_are_routed(self):
        src = self._read("multisession.py")
        self.assertIn("is_extras_command(text)", src)
        self.assertIn("extras_handle_command(", src)

    def test_extras_resume_is_called_on_session_start(self):
        self.assertIn("asyncio.create_task(resume_extras(user_client))", self._read("multisession.py"))

    def test_login_temp_client_is_registered_before_network_calls(self):
        src = self._read("bot_manager.py")
        register_at = src.index('state["temp_client"] = temp_client')
        connect_at = src.index("await temp_client.connect()", register_at)
        send_code_at = src.index("await temp_client.send_code_request(phone)", connect_at)
        self.assertLess(register_at, connect_at)
        self.assertLess(connect_at, send_code_at)

    def test_single_session_routes_and_attaches_extras(self):
        src = self._read("main.py")
        self.assertIn("attach_extras(client, client.uid)", src)
        self.assertIn("is_extras_command(text)", src)
        self.assertIn("extras_handle_command(ev, client, client.uid, text)", src)
        self.assertIn("asyncio.create_task(resume_extras(client))", src)

    def test_config_examples_are_valid_json(self):
        for rel in ("config.json", "config.example.json", "bot_config.example.json"):
            with open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8") as f:
                json.load(f)


if __name__ == "__main__":
    unittest.main()


# ───────────────────────── پنل تک‌سشن و تکمیل پنل مولتی‌سشن ─────────────────────────
class PanelRegressionTests(_Workdir):

    async def test_single_session_panel_root_and_category_are_textual(self):
        from modules.panel import panel_command

        client = mock.Mock()
        client.uid = 123
        root_event = mock.Mock()
        root_event.client = client
        root_event.sender_id = 123
        root_event.raw_text = ".پنل"
        root_event.chat_id = 456
        root_event.edit = mock.AsyncMock()
        await panel_command(root_event)
        self.assertIn("پنل تک‌سشن", root_event.edit.await_args.args[0])

        page_event = mock.Mock()
        page_event.client = client
        page_event.sender_id = 123
        page_event.raw_text = ".پنل 3"
        page_event.chat_id = 456
        page_event.edit = mock.AsyncMock()
        await panel_command(page_event)
        page_text = page_event.edit.await_args.args[0]
        self.assertIn("شکار خفاش", page_text)
        self.assertIn("تکرار پیام", _page_or_other())

    async def test_multisession_autobat_chat_toggle_is_saved(self):
        from modules import ltmpanel
        from modules.autobat import get_bat_cfg

        uid, chat_id = 789, -100123
        first = await ltmpanel._toggle_chat(None, uid, "b", chat_id)
        self.assertTrue(first)
        self.assertTrue(get_bat_cfg(uid)[str(chat_id)]["status"])
        second = await ltmpanel._toggle_chat(None, uid, "b", chat_id)
        self.assertFalse(second)
        self.assertFalse(get_bat_cfg(uid)[str(chat_id)]["status"])

    async def test_multisession_fish_and_fridge_preferences_are_exposed(self):
        from modules import ltmpanel
        from modules import userpanel

        fish_text, fish_kb = ltmpanel._prefs_page(123, 123, 456, "fish")
        fridge_text, fridge_kb = ltmpanel._prefs_page(123, 123, 456, "fridge")
        self.assertIn("تنظیمات ماهی", fish_text)
        self.assertIn("تنظیمات یخچال", fridge_text)
        self.assertGreaterEqual(len(fish_kb), 5)
        self.assertGreaterEqual(len(fridge_kb), 4)
        self.assertIn("autobat", ltmpanel.FEATURES)


def _page_or_other():
    from modules.panel import _page_text
    return _page_text("2")


class BackgroundLoopFeedbackTests(_Workdir):
    async def _run(self, text, enabled):
        ev = FakeEvent()
        client = mock.Mock()
        with mock.patch.object(extras, "BG_LOOPS_ENABLED", enabled), \
             mock.patch.object(extras, "safe_edit_or_silent", new=mock.AsyncMock()) as edit:
            await extras.handle_command(ev, client, 7001, text)
        return edit.await_args.args[1]

    async def test_online_on_explains_when_loops_disabled(self):
        msg = await self._run(".آنلاین روشن", False)
        self.assertIn("ENABLE_BG_LOOPS", msg)
        self.assertFalse(extras.flag_on(7001, "stay_online"))

    async def test_non_loop_flag_unchanged(self):
        msg = await self._run(".ضدحذف روشن", False)
        self.assertNotIn("ENABLE_BG_LOOPS", msg)
        self.assertTrue(extras.flag_on(7001, "anti_delete"))

    async def test_calc_command(self):
        msg = await self._run(".حساب 2*(3+4)", False)
        self.assertIn("14", msg)


class V14PanelBugfixTests(_Workdir):
    def test_main_registers_extras_handler_once(self):
        with open(os.path.join(PROJECT_ROOT, "main.py"), encoding="utf-8") as fh:
            src = fh.read()
        self.assertEqual(src.count("async def _extras_command_h"), 1)
        self.assertEqual(src.count("attach_extras(client, client.uid)"), 1)
        self.assertEqual(src.count("asyncio.create_task(resume_extras(client))"), 1)

    async def test_single_panel_background_loop_warning(self):
        from modules.panel import panel_command
        client = mock.Mock()
        client.uid = 321
        ev = mock.Mock()
        ev.client = client
        ev.sender_id = 321
        ev.raw_text = ".پنل on stay_online"
        ev.chat_id = 9
        ev.edit = mock.AsyncMock()
        with mock.patch.object(extras, "BG_LOOPS_ENABLED", False):
            await panel_command(ev)
        text = ev.edit.await_args.args[0]
        self.assertIn("ENABLE_BG_LOOPS=1", text)
        self.assertFalse(extras.flag_on(321, "stay_online"))

    async def test_single_panel_fridge_toggle_uses_saved_prefs(self):
        from modules import panel
        from modules import autofridge
        panel._save_pref(555, fridge_action="feed", fridge_mode="instant")
        client = mock.Mock()
        with mock.patch.object(autofridge, "start_autofridge", new=mock.AsyncMock()), \
             mock.patch.object(autofridge, "stop_autofridge", new=mock.AsyncMock()):
            self.assertTrue(await panel._toggle(client, 555, 42, "fridge"))
        cfg = autofridge.get_chat_fridge_mode(555, "42")
        self.assertEqual(cfg["action"], "feed")
        self.assertTrue(cfg["active"])


# ───────────────────────── Persistence and in-memory registry hardening ─────────────────────────
class AtomicPersistenceTests(_Workdir):

    def test_bot_data_save_failure_is_reported_and_original_is_preserved(self):
        import multisession
        original = '{"users": {"7": {"first_name": "A"}}}'
        with open("bot_data.json", "w", encoding="utf-8") as fh:
            fh.write(original)

        with mock.patch.object(multisession.os, "replace", side_effect=OSError("disk full")):
            with self.assertRaises(RuntimeError):
                multisession.save_bot_data({"users": {"8": {}}})

        with open("bot_data.json", "r", encoding="utf-8") as fh:
            self.assertEqual(fh.read(), original)
        self.assertFalse(any(name.endswith(".tmp") for name in os.listdir(".")))

    def test_bot_config_save_failure_is_reported_and_original_is_preserved(self):
        import multisession
        original = '{"mode": "private"}'
        with open("bot_config.json", "w", encoding="utf-8") as fh:
            fh.write(original)

        with mock.patch.object(multisession.os, "replace", side_effect=OSError("disk full")):
            with self.assertRaises(RuntimeError):
                multisession.save_bot_config({"mode": "public"})

        with open("bot_config.json", "r", encoding="utf-8") as fh:
            self.assertEqual(fh.read(), original)
        self.assertFalse(any(name.endswith(".tmp") for name in os.listdir(".")))

    def test_save_functions_reject_non_dictionary_payloads(self):
        import multisession
        with self.assertRaises(TypeError):
            multisession.save_bot_data([])
        with self.assertRaises(TypeError):
            multisession.save_bot_config([])


class BoundedLockRegistryTests(_Workdir):

    def test_fresh_message_lock_registry_does_not_retain_finished_users(self):
        import gc
        import weakref
        import bot_manager
        lock = bot_manager._fresh_message_lock(515151)
        lock_ref = weakref.ref(lock)
        self.assertIs(bot_manager._fresh_message_locks.get(515151), lock)
        del lock
        gc.collect()
        self.assertIsNone(lock_ref())
        self.assertNotIn(515151, bot_manager._fresh_message_locks)

    def test_session_start_lock_registry_does_not_retain_finished_users(self):
        import gc
        import weakref
        import multisession
        lock = asyncio.Lock()
        multisession._start_locks[616161] = lock
        lock_ref = weakref.ref(lock)
        del lock
        gc.collect()
        self.assertIsNone(lock_ref())
        self.assertNotIn(616161, multisession._start_locks)
