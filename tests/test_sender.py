"""ChatGPTSender のユニットテスト。"""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from oca_external_communication.sender import (
    ChatGPTSender,
    COMPOSER_SELECTOR,
    SEND_BUTTON_SELECTOR,
)


class TestChatGPTSender(unittest.TestCase):

    def setUp(self):
        self.session = Mock()
        self.page = Mock()
        self.session.page = self.page
        self.page.url = "https://chatgpt.com/"

        self.composer = Mock()
        self.send_button = Mock()

        self.page.locator.side_effect = [
            self.composer,
            self.send_button,
        ]

        self.sender = ChatGPTSender(self.session)

    def test_constructor_default_timeout(self):
        self.assertEqual(self.sender._timeout_ms, 15000)

    def test_constructor_custom_timeout(self):
        sender = ChatGPTSender(self.session, timeout_ms=5000)
        self.assertEqual(sender._timeout_ms, 5000)

    def test_constructor_rejects_invalid_timeout(self):
        for value in (0, -1, True, "1000", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    ChatGPTSender(self.session, timeout_ms=value)

    def test_open_navigates_to_chatgpt(self):
        self.page.url = "about:blank"

        result = self.sender.open()

        self.page.goto.assert_called_once_with(
            "https://chatgpt.com/",
            wait_until="domcontentloaded",
            timeout=15000,
        )
        self.assertIs(result, self.sender)

    def test_open_does_not_navigate_when_already_on_chatgpt(self):
        result = self.sender.open()

        self.page.goto.assert_not_called()
        self.assertIs(result, self.sender)

    def test_open_wraps_navigation_timeout(self):
        self.page.url = "about:blank"
        self.page.goto.side_effect = PlaywrightTimeoutError(
            "navigation timeout"
        )

        with self.assertRaisesRegex(RuntimeError, "タイムアウト"):
            self.sender.open()

    def test_send_prompt_rejects_empty_prompt(self):
        for prompt in ("", "   ", "\n", None, 123):
            with self.subTest(prompt=prompt):
                with self.assertRaises(ValueError):
                    self.sender.send_prompt(prompt)

    def test_send_prompt_requires_started_session(self):
        self.session.page = None

        with self.assertRaises(RuntimeError):
            self.sender.send_prompt("test prompt")

    def test_send_prompt_uses_verified_composer_selector(self):
        self.sender.send_prompt("test prompt")

        self.page.locator.assert_any_call(COMPOSER_SELECTOR)
        self.assertEqual(
            COMPOSER_SELECTOR,
            'textarea[aria-label="ChatGPT とチャット"]',
        )

    def test_send_prompt_uses_verified_send_button_selector(self):
        self.sender.send_prompt("test prompt")

        self.page.locator.assert_any_call(SEND_BUTTON_SELECTOR)
        self.assertEqual(
            SEND_BUTTON_SELECTOR,
            'button[aria-label="メッセージを送信します"]',
        )

    def test_send_prompt_fills_composer(self):
        result = self.sender.send_prompt("test prompt")

        self.composer.fill.assert_called_once_with(
            "test prompt",
            timeout=15000,
        )
        self.assertIs(result, True)

    def test_send_prompt_clicks_send_button(self):
        self.sender.send_prompt("test prompt")

        self.send_button.click.assert_called_once_with(
            timeout=15000,
        )

    def test_send_prompt_waits_for_composer_visibility(self):
        self.sender.send_prompt("test prompt")

        self.composer.wait_for.assert_called_once_with(
            state="visible",
            timeout=15000,
        )

    def test_send_prompt_waits_for_send_button_visibility(self):
        self.sender.send_prompt("test prompt")

        self.send_button.wait_for.assert_called_once_with(
            state="visible",
            timeout=15000,
        )

    def test_send_prompt_does_not_check_send_button_enabled(self):
        self.sender.send_prompt("test prompt")

        self.send_button.is_enabled.assert_not_called()
        self.send_button.click.assert_called_once_with(
            timeout=15000,
        )

    def test_send_prompt_waits_for_send_acceptance(self):
        self.sender.send_prompt("test prompt")

        self.page.wait_for_function.assert_called_once()

        args = self.page.wait_for_function.call_args
        self.assertEqual(args.kwargs["timeout"], 15000)

        script = args.args[0]
        self.assertIn(
            'textarea[aria-label="ChatGPT とチャット"]',
            script,
        )

    def test_send_prompt_wraps_timeout(self):
        self.page.wait_for_function.side_effect = (
            PlaywrightTimeoutError("send timeout")
        )

        with self.assertRaisesRegex(RuntimeError, "送信受付"):
            self.sender.send_prompt("test prompt")

    def test_send_prompt_navigates_when_not_on_chatgpt(self):
        self.page.url = "about:blank"

        self.sender.send_prompt("test prompt")

        self.page.goto.assert_called_once_with(
            "https://chatgpt.com/",
            wait_until="domcontentloaded",
            timeout=15000,
        )

    def test_send_prompt_file_reads_utf8_and_sends(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            prompt_path = Path(temp_dir) / "prompt.txt"
            prompt_text = (
                "日本語のプロンプト\n\nコードを生成してください。"
            )
            prompt_path.write_text(
                prompt_text,
                encoding="utf-8",
            )

            result = self.sender.send_prompt_file(prompt_path)

        self.composer.fill.assert_called_once_with(
            prompt_text,
            timeout=15000,
        )
        self.assertIs(result, True)

    def test_send_prompt_file_rejects_missing_file(self):
        missing_path = (
            Path(tempfile.gettempdir())
            / "oca_sender_missing_prompt.txt"
        )

        with self.assertRaises(FileNotFoundError):
            self.sender.send_prompt_file(missing_path)

    def test_send_prompt_file_rejects_empty_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            prompt_path = Path(temp_dir) / "empty.txt"
            prompt_path.write_text("", encoding="utf-8")

            with self.assertRaises(ValueError):
                self.sender.send_prompt_file(prompt_path)


if __name__ == "__main__":
    unittest.main()