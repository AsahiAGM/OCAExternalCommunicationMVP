"""PlaywrightSender のユニットテスト。"""

import unittest
from unittest.mock import Mock

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from oca_external_communication.adapters import ChatGPTAdapter
from oca_external_communication.sender import (
    PlaywrightSender,
    Sender,
)


class TestPlaywrightSender(unittest.TestCase):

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

        self.adapter = ChatGPTAdapter()

        self.sender = PlaywrightSender(
            session=self.session,
            adapter=self.adapter,
        )

    def test_implements_sender_interface(self):
        self.assertIsInstance(
            self.sender,
            Sender,
        )

    def test_constructor_rejects_invalid_adapter(self):
        with self.assertRaises(TypeError):
            PlaywrightSender(
                session=self.session,
                adapter=object(),
            )

    def test_constructor_rejects_invalid_timeout(self):
        for value in (0, -1, True, "1000", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    PlaywrightSender(
                        self.session,
                        self.adapter,
                        timeout_ms=value,
                    )

    def test_open_uses_adapter_url(self):
        self.page.url = "about:blank"

        result = self.sender.open()

        self.page.goto.assert_called_once_with(
            self.adapter.url,
            wait_until="domcontentloaded",
            timeout=15000,
        )

        self.assertIs(result, self.sender)

    def test_open_does_not_navigate_on_target_url(self):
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

    def test_send_prompt_uses_adapter_selectors(self):
        self.sender.send_prompt("test prompt")

        self.page.locator.assert_any_call(
            self.adapter.composer_selector
        )

        self.page.locator.assert_any_call(
            self.adapter.send_button_selector
        )

    def test_send_prompt_fills_composer(self):
        result = self.sender.send_prompt("test prompt")

        self.composer.fill.assert_called_once_with(
            "test prompt",
            timeout=15000,
        )

        self.assertIs(result, True)

    def test_send_prompt_clicks_button(self):
        self.sender.send_prompt("test prompt")

        self.send_button.click.assert_called_once_with(
            timeout=15000,
        )

    def test_send_prompt_waits_for_acceptance(self):
        self.sender.send_prompt("test prompt")

        self.page.wait_for_function.assert_called_once_with(
            self.adapter.send_accepted_script,
            timeout=15000,
        )

    def test_send_prompt_wraps_timeout(self):
        self.page.wait_for_function.side_effect = (
            PlaywrightTimeoutError("send timeout")
        )

        with self.assertRaisesRegex(RuntimeError, "送信受付"):
            self.sender.send_prompt("test prompt")

    def test_send_prompt_opens_target_url_when_needed(self):
        self.page.url = "about:blank"

        self.sender.send_prompt("test prompt")

        self.page.goto.assert_called_once_with(
            self.adapter.url,
            wait_until="domcontentloaded",
            timeout=15000,
        )


if __name__ == "__main__":
    unittest.main()
