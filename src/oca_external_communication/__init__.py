"""OCA External Communication MVP パッケージ。"""

from .browser import BrowserOperator
from .session import BrowserSessionManager
from .adapters import AIServiceAdapter, ChatGPTAdapter
from .sender import Sender, PlaywrightSender, ChatGPTSender
from .response import ManualResponseInput
from .communication import ExternalAICommunication

__all__ = [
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
