"""ExternalAICommunication のユニットテスト。"""

import unittest
from unittest.mock import  MagicMock,Mock, patch

from oca_external_communication.communication import (
    ExternalAICommunication,
)


class TestExternalAICommunication(unittest.TestCase):

    def setUp(self):
        self.session = MagicMock()

        self.communication = ExternalAICommunication(
            session=self.session
        )

    def test_constructor_creates_components(self):
        self.assertIs(
            self.communication._session,
            self.session,
        )

        self.assertIsNotNone(
            self.communication._sender
        )

        self.assertIsNotNone(
            self.communication._response_input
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

    def test_start_starts_session(self):
        result = self.communication.start()

        self.session.start.assert_called_once_with()

        self.assertIs(
            result,
            self.communication,
        )

    def test_send_prompt_delegates_to_sender(self):
        with patch.object(
            self.communication._sender,
            "send_prompt",
            return_value=True,
        ) as mock_send:
            result = self.communication.send_prompt(
                "test prompt"
            )

        mock_send.assert_called_once_with(
            "test prompt"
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
