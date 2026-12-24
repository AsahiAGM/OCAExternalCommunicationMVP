"""AIServiceAdapter と ChatGPTAdapter のテスト。"""

import unittest

from oca_external_communication.adapters import (
    AIServiceAdapter,
    ChatGPTAdapter,
)


class TestChatGPTAdapter(unittest.TestCase):

    def setUp(self):
        self.adapter = ChatGPTAdapter()

    def test_adapter_implements_common_interface(self):
        self.assertIsInstance(
            self.adapter,
            AIServiceAdapter,
        )

    def test_url(self):
        self.assertEqual(
            self.adapter.url,
            "https://chatgpt.com/",
        )

    def test_composer_selector(self):
        self.assertEqual(
            self.adapter.composer_selector,
            'textarea[aria-label="ChatGPT とチャット"]',
        )

    def test_send_button_selector(self):
        self.assertEqual(
            self.adapter.send_button_selector,
            'button[aria-label="メッセージを送信します"]',
        )

    def test_send_accepted_script(self):
        self.assertIn(
            "textarea",
            self.adapter.send_accepted_script,
        )

    def test_is_target_url(self):
        self.assertTrue(
            self.adapter.is_target_url(
                "https://chatgpt.com/"
            )
        )

        self.assertTrue(
            self.adapter.is_target_url(
                "https://www.chatgpt.com/"
            )
        )

    def test_rejects_other_urls(self):
        self.assertFalse(
            self.adapter.is_target_url(
                "https://example.com/"
            )
        )

        self.assertFalse(
            self.adapter.is_target_url(
                "https://not-chatgpt.com/"
            )
        )


if __name__ == "__main__":
    unittest.main()
