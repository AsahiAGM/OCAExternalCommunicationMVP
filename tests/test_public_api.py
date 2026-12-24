"""パッケージ公開APIのテスト。"""

import unittest

import oca_external_communication as package

from oca_external_communication import (
    BrowserOperator,
    BrowserSessionManager,
    AIServiceAdapter,
    ChatGPTAdapter,
    Sender,
    PlaywrightSender,
    ChatGPTSender,
    ManualResponseInput,
    ExternalAICommunication,
)

from oca_external_communication.browser import (
    BrowserOperator as BrowserOperatorModule,
)
from oca_external_communication.session import (
    BrowserSessionManager as BrowserSessionManagerModule,
)
from oca_external_communication.adapters import (
    AIServiceAdapter as AIServiceAdapterModule,
    ChatGPTAdapter as ChatGPTAdapterModule,
)
from oca_external_communication.sender import (
    Sender as SenderModule,
    PlaywrightSender as PlaywrightSenderModule,
    ChatGPTSender as ChatGPTSenderModule,
)
from oca_external_communication.response import (
    ManualResponseInput as ManualResponseInputModule,
)
from oca_external_communication.communication import (
    ExternalAICommunication as ExternalAICommunicationModule,
)


class TestPublicAPI(unittest.TestCase):

    def test_all_exports(self):
        expected = [
            "BrowserOperator",
            "BrowserSessionManager",
            "AIServiceAdapter",
            "ChatGPTAdapter",
            "Sender",
            "PlaywrightSender",
            "ChatGPTSender",
            "ManualResponseInput",
            "ExternalAICommunication",
        ]

        self.assertEqual(
            package.__all__,
            expected,
        )

    def test_all_public_classes_are_available(self):
        for name in package.__all__:
            with self.subTest(name=name):
                self.assertTrue(
                    hasattr(package, name)
                )

                self.assertIsNotNone(
                    getattr(package, name)
                )

    def test_package_imports_reference_original_classes(self):
        self.assertIs(BrowserOperator, BrowserOperatorModule)
        self.assertIs(BrowserSessionManager, BrowserSessionManagerModule)
        self.assertIs(AIServiceAdapter, AIServiceAdapterModule)
        self.assertIs(ChatGPTAdapter, ChatGPTAdapterModule)
        self.assertIs(Sender, SenderModule)
        self.assertIs(PlaywrightSender, PlaywrightSenderModule)
        self.assertIs(ChatGPTSender, ChatGPTSenderModule)
        self.assertIs(ManualResponseInput, ManualResponseInputModule)
        self.assertIs(
            ExternalAICommunication,
            ExternalAICommunicationModule,
        )

    def test_new_sender_and_adapter_inheritance(self):
        self.assertTrue(
            issubclass(ChatGPTAdapter, AIServiceAdapter)
        )

        self.assertTrue(
            issubclass(PlaywrightSender, Sender)
        )

        self.assertTrue(
            issubclass(ChatGPTSender, PlaywrightSender)
        )


if __name__ == "__main__":
    unittest.main()