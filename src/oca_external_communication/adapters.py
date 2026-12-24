"""外部AIサービス固有の設定を定義するAdapter。"""

from abc import ABC, abstractmethod
from urllib.parse import urlparse


class AIServiceAdapter(ABC):
    """外部AIサービス固有の情報を提供する共通インターフェース。"""

    @property
    @abstractmethod
    def url(self):
        """対象AIサービスのURL。"""
        raise NotImplementedError

    @property
    @abstractmethod
    def composer_selector(self):
        """プロンプト入力欄のSelector。"""
        raise NotImplementedError

    @property
    @abstractmethod
    def send_button_selector(self):
        """送信ボタンのSelector。"""
        raise NotImplementedError

    @property
    @abstractmethod
    def send_accepted_script(self):
        """送信受付を確認するJavaScript。"""
        raise NotImplementedError

    @abstractmethod
    def is_target_url(self, url):
        """指定URLが対象サービスのURLか判定する。"""
        raise NotImplementedError


class ChatGPTAdapter(AIServiceAdapter):
    """ChatGPT固有のブラウザ情報を提供する。"""

    URL = "https://chatgpt.com/"

    COMPOSER_SELECTOR = (
        'textarea[aria-label="ChatGPT とチャット"]'
    )

    SEND_BUTTON_SELECTOR = (
        'button[aria-label="メッセージを送信します"]'
    )

    SEND_ACCEPTED_SCRIPT = """
    () => {
        const element = document.querySelector(
            'textarea[aria-label="ChatGPT とチャット"]'
        );

        if (!element) {
            return false;
        }

        const content = element.value;

        return typeof content === "string"
            && content.trim() === "";
    }
    """

    @property
    def url(self):
        return self.URL

    @property
    def composer_selector(self):
        return self.COMPOSER_SELECTOR

    @property
    def send_button_selector(self):
        return self.SEND_BUTTON_SELECTOR

    @property
    def send_accepted_script(self):
        return self.SEND_ACCEPTED_SCRIPT

    def is_target_url(self, url):
        hostname = urlparse(url).hostname
        return hostname in (
            "chatgpt.com",
            "www.chatgpt.com",
        )


__all__ = [
    "AIServiceAdapter",
    "ChatGPTAdapter",
]
