"""ExternalAICommunication のユニットテスト。"""

import unittest
from unittest.mock import MagicMock, patch

from oca_external_communication.communication import (
    ExternalAICommunication,
)
from oca_external_communication.response import ManualResponseInput
from oca_external_communication.sender import (
    ChatGPTSender,
    Sender,
)


class FakeSender(Sender):
    """テスト用 Sender。"""

    def __init__(self):
        self.sent_prompts = []

    def send_prompt(self, prompt):
        self.sent_prompts.append(prompt)
        return True


class TestExternalAICommunication(unittest.TestCase):

    def setUp(self):
        self.session = MagicMock()
        self.sender = FakeSender()

        self.communication = ExternalAICommunication(
            session=self.session,
            sender=self.sender,
        )

    def test_constructor_uses_injected_components(self):
        self.assertIs(
            self.communication._session,
            self.session,
        )

        self.assertIs(
            self.communication._sender,
            self.sender,
        )

        self.assertIsInstance(
            self.communication._response_input,
            ManualResponseInput,
        )

    def test_constructor_creates_default_session(self):
        with patch(
            "oca_external_communication.communication."
            "BrowserSessionManager"
        ) as mock_session:
            communication = ExternalAICommunication()

        mock_session.assert_called_once_with()

        self.assertIs(
            communication._session,
            mock_session.return_value,
        )

    def test_constructor_creates_default_sender(self):
        with patch(
            "oca_external_communication.communication."
            "BrowserSessionManager"
        ) as mock_session:
            communication = ExternalAICommunication()

        self.assertIsInstance(
            communication._sender,
            ChatGPTSender,
        )

        self.assertIs(
            communication._sender._session,
            mock_session.return_value,
        )

    def test_constructor_rejects_invalid_sender(self):
        with self.assertRaises(TypeError):
            ExternalAICommunication(
                session=self.session,
                sender=object(),
            )

    def test_constructor_requires_session_for_injected_sender(self):
        with self.assertRaises(ValueError):
            ExternalAICommunication(
                sender=self.sender,
            )

    def test_start_starts_session(self):
        result = self.communication.start()

        self.session.start.assert_called_once_with()

        self.assertIs(
            result,
            self.communication,
        )

    def test_send_prompt_delegates_to_injected_sender(self):
        result = self.communication.send_prompt(
            "test prompt"
        )

        self.assertEqual(
            self.sender.sent_prompts,
            ["test prompt"],
        )

        self.assertIs(result, True)

    def test_read_response_delegates_to_response_input(self):
        with patch.object(
            self.communication._response_input,
            "read_response",
            return_value="test response",
        ) as mock_read:
            result = self.communication.read_response(
                "response.txt"
            )

        mock_read.assert_called_once_with(
            "response.txt"
        )

        self.assertEqual(
            result,
            "test response",
        )

    def test_close_closes_session(self):
        self.communication.close()

        self.session.close.assert_called_once_with()

    def test_context_manager_starts_session(self):
        with self.communication as entered:
            self.assertIs(
                entered,
                self.communication,
            )

        self.session.start.assert_called_once_with()

    def test_context_manager_delegates_exit(self):
        self.communication.__exit__(
            None,
            None,
            None,
        )

        self.session.__exit__.assert_called_once_with(
            None,
            None,
            None,
        )


if __name__ == "__main__":
    unittest.main()
