"""BrowserSessionManager のユニットテスト。"""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import oca_external_communication.session as session_module
from oca_external_communication.session import BrowserSessionManager


class TestBrowserSessionManager(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.profile_dir = Path(self.temp_dir.name) / "profile"

        self.playwright_manager = Mock()
        self.playwright = Mock()
        self.context = Mock()
        self.page = Mock()

        self.playwright_manager.start.return_value = self.playwright
        self.playwright.chromium.launch_persistent_context.return_value = (
            self.context
        )
        self.context.pages = [self.page]

        self.playwright_patcher = patch(
            "oca_external_communication.session.sync_playwright",
            return_value=self.playwright_manager,
        )
        self.mock_sync_playwright = self.playwright_patcher.start()
        self.addCleanup(self.playwright_patcher.stop)

    def create_session(self):
        return BrowserSessionManager(
            user_data_dir=str(self.profile_dir),
            headless=True,
        )

    def test_constructor_defaults(self):
        session = BrowserSessionManager()

        self.assertFalse(session._headless)
        self.assertIsNone(session.sync_api)
        self.assertIsNone(session.context)
        self.assertIsNone(session.page)
        self.assertFalse(session._started)
        self.mock_sync_playwright.assert_not_called()

    def test_constructor_custom_values(self):
        session = BrowserSessionManager(
            user_data_dir=str(self.profile_dir),
            headless=True,
        )

        self.assertTrue(session._headless)
        self.assertEqual(
            session._user_data_dir,
            str(self.profile_dir),
        )

    def test_default_profile_path(self):
        fake_file = (
            Path(self.temp_dir.name)
            / "repository"
            / "src"
            / "oca_external_communication"
            / "session.py"
        )
        fake_file.parent.mkdir(parents=True)

        with patch.object(session_module, "__file__", str(fake_file)):
            session = BrowserSessionManager()
            expected = (
                fake_file.resolve().parents[2] / ".browser_profile"
            )
            self.assertEqual(
                session._get_user_data_dir(),
                str(expected),
            )

    def test_custom_profile_path(self):
        session = self.create_session()

        self.assertEqual(
            session._get_user_data_dir(),
            str(self.profile_dir.resolve()),
        )

    def test_start_creates_profile_directory(self):
        session = self.create_session()

        session.start()

        self.assertTrue(self.profile_dir.is_dir())

    def test_start_launches_persistent_context(self):
        session = self.create_session()

        result = session.start()

        self.assertIs(result, session)
        self.playwright_manager.start.assert_called_once_with()
        self.playwright.chromium.launch_persistent_context.assert_called_once_with(
            user_data_dir=str(self.profile_dir.resolve()),
            headless=True,
        )
        self.assertIs(session.sync_api, self.playwright)
        self.assertIs(session.context, self.context)
        self.assertIs(session.page, self.page)
        self.assertTrue(session._started)

    def test_start_reuses_existing_page(self):
        session = self.create_session()
        self.context.pages = [self.page]

        session.start()

        self.assertIs(session.page, self.page)
        self.context.new_page.assert_not_called()

    def test_start_creates_page_when_none_exists(self):
        session = self.create_session()
        self.context.pages = []
        self.context.new_page.return_value = self.page

        session.start()

        self.context.new_page.assert_called_once_with()
        self.assertIs(session.page, self.page)

    def test_start_is_idempotent(self):
        session = self.create_session()

        first_result = session.start()
        second_result = session.start()

        self.assertIs(first_result, session)
        self.assertIs(second_result, session)
        self.playwright_manager.start.assert_called_once_with()
        self.playwright.chromium.launch_persistent_context.assert_called_once()

    def test_start_failure_stops_playwright(self):
        session = self.create_session()
        self.playwright.chromium.launch_persistent_context.side_effect = (
            ValueError("launch failed")
        )

        with self.assertRaisesRegex(RuntimeError, "初期化に失敗"):
            session.start()

        self.playwright.stop.assert_called_once_with()
        self.assertIsNone(session.sync_api)
        self.assertIsNone(session.context)
        self.assertIsNone(session.page)
        self.assertFalse(session._started)

    def test_start_failure_closes_context_before_stopping_playwright(self):
        session = self.create_session()
        events = []

        self.context.pages = []
        self.context.new_page.side_effect = ValueError("page failed")
        self.context.close.side_effect = lambda: events.append("context.close")
        self.playwright.stop.side_effect = lambda: events.append("playwright.stop")

        with self.assertRaises(RuntimeError):
            session.start()

        self.assertEqual(
            events,
            ["context.close", "playwright.stop"],
        )

    def test_start_failure_preserves_original_exception_as_cause(self):
        session = self.create_session()
        original_error = ValueError("original error")
        self.playwright.chromium.launch_persistent_context.side_effect = (
            original_error
        )

        with self.assertRaises(RuntimeError) as raised:
            session.start()

        self.assertIs(raised.exception.__cause__, original_error)

    def test_close_releases_resources_in_order(self):
        session = self.create_session()
        session.start()

        events = []
        self.context.close.side_effect = lambda: events.append("context.close")
        self.playwright.stop.side_effect = lambda: events.append("playwright.stop")

        session.close()

        self.assertEqual(
            events,
            ["context.close", "playwright.stop"],
        )
        self.assertIsNone(session.sync_api)
        self.assertIsNone(session.context)
        self.assertIsNone(session.page)
        self.assertFalse(session._started)

    def test_close_is_idempotent(self):
        session = self.create_session()

        session.close()
        session.close()

        self.playwright.stop.assert_not_called()
        self.context.close.assert_not_called()

    def test_close_stops_playwright_even_if_context_close_fails(self):
        session = self.create_session()
        session.start()

        self.context.close.side_effect = RuntimeError("close failed")

        with self.assertRaisesRegex(RuntimeError, "close failed"):
            session.close()

        self.playwright.stop.assert_called_once_with()
        self.assertIsNone(session.context)
        self.assertIsNone(session.sync_api)
        self.assertIsNone(session.page)
        self.assertFalse(session._started)

    def test_close_propagates_playwright_stop_failure(self):
        session = self.create_session()
        session.start()

        self.playwright.stop.side_effect = RuntimeError("stop failed")

        with self.assertRaisesRegex(RuntimeError, "stop failed"):
            session.close()

        self.assertIsNone(session.sync_api)
        self.assertIsNone(session.context)
        self.assertIsNone(session.page)
        self.assertFalse(session._started)

    def test_context_manager_normal_exit(self):
        session = self.create_session()

        with session as entered:
            self.assertIs(entered, session)
            self.assertTrue(session._started)

        self.context.close.assert_called_once_with()
        self.playwright.stop.assert_called_once_with()
        self.assertFalse(session._started)

    def test_context_manager_preserves_body_exception(self):
        session = self.create_session()

        with self.assertRaisesRegex(ValueError, "body error"):
            with session:
                self.context.close.side_effect = RuntimeError("close error")
                raise ValueError("body error")

        self.playwright.stop.assert_called_once_with()

    def test_is_authenticated_true(self):
        session = self.create_session()
        session.start()

        checker = Mock(return_value=True)

        result = session.is_authenticated(checker)

        self.assertIs(result, True)
        checker.assert_called_once_with(self.page)

    def test_is_authenticated_false(self):
        session = self.create_session()
        session.start()

        checker = Mock(return_value=False)

        result = session.is_authenticated(checker)

        self.assertIs(result, False)
        checker.assert_called_once_with(self.page)

    def test_is_authenticated_rejects_non_callable(self):
        session = self.create_session()
        session.start()

        with self.assertRaises(TypeError):
            session.is_authenticated("not callable")

    def test_is_authenticated_rejects_non_boolean_result(self):
        session = self.create_session()
        session.start()

        with self.assertRaises(TypeError):
            session.is_authenticated(lambda page: "true")

    def test_is_authenticated_requires_started_session(self):
        session = self.create_session()

        with self.assertRaises(RuntimeError):
            session.is_authenticated(lambda page: True)

    def test_is_authenticated_propagates_checker_exception(self):
        session = self.create_session()
        session.start()

        original_error = ValueError("checker failed")

        def checker(page):
            raise original_error

        with self.assertRaises(ValueError) as raised:
            session.is_authenticated(checker)

        self.assertIs(raised.exception, original_error)


if __name__ == "__main__":
    unittest.main()