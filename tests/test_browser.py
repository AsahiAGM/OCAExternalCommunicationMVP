import unittest
from unittest.mock import MagicMock, Mock, call, patch

from oca_external_communication import BrowserOperator


class TestBrowserOperator(unittest.TestCase):

    def setUp(self):
        self.operator = BrowserOperator()

        self.manager = MagicMock()
        self.playwright = MagicMock()
        self.browser = MagicMock()
        self.context = MagicMock()
        self.page = MagicMock()

        self.manager.start.return_value = self.playwright
        self.playwright.chromium.launch.return_value = self.browser
        self.browser.new_context.return_value = self.context
        self.context.new_page.return_value = self.page

        self.patcher = patch(
            "oca_external_communication.browser.sync_playwright",
            return_value=self.manager
        )
        self.mock_sync_playwright = self.patcher.start()
        self.addCleanup(self.patcher.stop)

        self.lifecycle = Mock()
        self.lifecycle.attach_mock(self.manager.start, "start")
        self.lifecycle.attach_mock(
            self.playwright.chromium.launch, "launch"
        )
        self.lifecycle.attach_mock(
            self.browser.new_context, "new_context"
        )
        self.lifecycle.attach_mock(
            self.context.new_page, "new_page"
        )
        self.lifecycle.attach_mock(self.context.close, "context_close")
        self.lifecycle.attach_mock(self.browser.close, "browser_close")
        self.lifecycle.attach_mock(self.playwright.stop, "stop")

    def test_constructor_default_values(self):
        operator = BrowserOperator()

        self.assertTrue(operator.headless)
        self.assertIsNone(operator.sync_api)
        self.assertIsNone(operator.browser)
        self.assertIsNone(operator.context)
        self.assertIsNone(operator.page)

    def test_constructor_headless_false(self):
        operator = BrowserOperator(headless=False)

        self.assertFalse(operator.headless)

    def test_constructor_does_not_start_playwright(self):
        self.mock_sync_playwright.assert_not_called()

    def test_init_returns_self(self):
        result = self.operator.init()

        self.assertIs(result, self.operator)

    def test_init_creates_all_resources(self):
        self.operator.init()

        self.assertIs(self.operator.sync_api, self.playwright)
        self.assertIs(self.operator.browser, self.browser)
        self.assertIs(self.operator.context, self.context)
        self.assertIs(self.operator.page, self.page)

    def test_init_calls_resources_in_correct_order(self):
        self.operator.init()

        self.assertEqual(
            self.lifecycle.mock_calls,
            [
                call.start(),
                call.launch(headless=True),
                call.new_context(),
                call.new_page(),
            ],
        )

    def test_init_is_idempotent(self):
        self.operator.init()

        first_calls = self.lifecycle.mock_calls.copy()

        self.operator.init()

        self.assertEqual(self.lifecycle.mock_calls, first_calls)

    def test_init_respects_headless_false(self):
        operator = BrowserOperator(headless=False)
        operator.init()

        self.playwright.chromium.launch.assert_called_once_with(
            headless=False
        )

    def test_goto_calls_page_goto(self):
        self.operator.init()

        result = self.operator.goto("https://example.com")

        self.page.goto.assert_called_once_with("https://example.com")
        self.assertIs(result, self.operator)

    def test_goto_rejects_empty_string(self):
        self.operator.init()

        with self.assertRaises(ValueError):
            self.operator.goto("")

    def test_goto_rejects_whitespace_string(self):
        self.operator.init()

        with self.assertRaises(ValueError):
            self.operator.goto("   ")

    def test_goto_rejects_non_string(self):
        self.operator.init()

        with self.assertRaises(ValueError):
            self.operator.goto(None)

    def test_goto_rejects_uninitialized_browser(self):
        with self.assertRaises(RuntimeError):
            self.operator.goto("https://example.com")

    def test_goto_wraps_page_exception(self):
        self.operator.init()
        self.page.goto.side_effect = Exception("navigation error")

        with self.assertRaises(RuntimeError):
            self.operator.goto("https://example.com")

    def test_close_releases_resources_in_correct_order(self):
        self.operator.init()
        self.lifecycle.reset_mock()

        self.operator.close()

        self.assertEqual(
            self.lifecycle.mock_calls,
            [
                call.context_close(),
                call.browser_close(),
                call.stop(),
            ],
        )

    def test_close_is_idempotent(self):
        self.operator.init()
        self.operator.close()

        self.lifecycle.reset_mock()

        self.operator.close()

        self.assertEqual(self.lifecycle.mock_calls, [])

    def test_close_continues_after_context_close_failure(self):
        self.operator.init()
        self.context.close.side_effect = Exception("context close error")

        self.lifecycle.reset_mock()

        with self.assertRaises(Exception):
            self.operator.close()

        self.assertEqual(
            self.lifecycle.mock_calls,
            [
                call.context_close(),
                call.browser_close(),
                call.stop(),
            ],
        )

    def test_init_failure_during_playwright_start(self):
        self.manager.start.side_effect = Exception("start error")

        with self.assertRaises(RuntimeError):
            self.operator.init()

    def test_init_failure_during_browser_launch(self):
        self.playwright.chromium.launch.side_effect = Exception(
            "launch error"
        )

        with self.assertRaises(RuntimeError):
            self.operator.init()

        self.playwright.stop.assert_called_once()

    def test_init_failure_during_context_creation(self):
        self.browser.new_context.side_effect = Exception(
            "context error"
        )

        with self.assertRaises(RuntimeError):
            self.operator.init()

        self.browser.close.assert_called_once()
        self.playwright.stop.assert_called_once()

    def test_init_failure_during_page_creation(self):
        self.context.new_page.side_effect = Exception("page error")

        with self.assertRaises(RuntimeError):
            self.operator.init()

        self.context.close.assert_called_once()
        self.browser.close.assert_called_once()
        self.playwright.stop.assert_called_once()

    def test_context_manager_initializes_and_closes(self):
        with self.operator as operator:
            self.assertIs(operator, self.operator)
            self.assertIsNotNone(self.operator.page)

        self.assertIsNone(self.operator.page)
        self.context.close.assert_called_once()
        self.browser.close.assert_called_once()
        self.playwright.stop.assert_called_once()

    def test_context_manager_closes_after_body_exception(self):
        with self.assertRaises(ValueError):
            with self.operator:
                raise ValueError("body error")

        self.context.close.assert_called_once()
        self.browser.close.assert_called_once()
        self.playwright.stop.assert_called_once()

    def test_context_manager_preserves_body_exception_if_cleanup_fails(self):
        self.context.close.side_effect = Exception("cleanup error")

        with self.assertRaisesRegex(ValueError, "body error"):
            with self.operator:
                raise ValueError("body error")

        self.browser.close.assert_called_once()
        self.playwright.stop.assert_called_once()


if __name__ == "__main__":
    unittest.main()
