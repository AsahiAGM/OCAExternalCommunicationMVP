"""外部 AI へのプロンプト送信機能。"""

from abc import ABC, abstractmethod
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from .adapters import (
    AIServiceAdapter,
    ChatGPTAdapter,
)


# 既存コードとの互換性維持のため再公開する。
CHATGPT_URL = ChatGPTAdapter.URL
COMPOSER_SELECTOR = ChatGPTAdapter.COMPOSER_SELECTOR
SEND_BUTTON_SELECTOR = ChatGPTAdapter.SEND_BUTTON_SELECTOR
SEND_ACCEPTED_SCRIPT = ChatGPTAdapter.SEND_ACCEPTED_SCRIPT


class Sender(ABC):
    """外部 AI への送信機能の共通インターフェース。"""

    @abstractmethod
    def send_prompt(self, prompt):
        """プロンプトを外部 AI へ送信する。"""
        raise NotImplementedError


class PlaywrightSender(Sender):
    """Adapter を利用して Playwright 経由でプロンプトを送信する。"""

    def __init__(self, session, adapter, timeout_ms=15000):
        if not isinstance(adapter, AIServiceAdapter):
            raise TypeError(
                "adapter は AIServiceAdapter の実装である必要があります"
            )

        if (
            not isinstance(timeout_ms, int)
            or isinstance(timeout_ms, bool)
            or timeout_ms <= 0
        ):
            raise ValueError(
                "timeout_ms は正の整数で指定してください"
            )

        self._session = session
        self._adapter = adapter
        self._timeout_ms = timeout_ms

    def _get_page(self):
        page = self._session.page

        if page is None:
            raise RuntimeError(
                "ブラウザセッションが開始されていません"
            )

        return page

    def open(self):
        """Adapter が指定する外部 AI サービスを開く。"""

        page = self._get_page()

        if not self._adapter.is_target_url(page.url):
            try:
                page.goto(
                    self._adapter.url,
                    wait_until="domcontentloaded",
                    timeout=self._timeout_ms,
                )
            except PlaywrightTimeoutError as exc:
                raise RuntimeError(
                    "外部 AI サービスへのアクセスがタイムアウトしました"
                ) from exc

        return self

    def send_prompt(self, prompt):
        """プロンプトを入力して外部 AI サービスへ送信する。"""

        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError(
                "プロンプトは空でない文字列で指定してください"
            )

        page = self._get_page()

        if not self._adapter.is_target_url(page.url):
            self.open()

        try:
            composer = page.locator(
                self._adapter.composer_selector
            )

            composer.wait_for(
                state="visible",
                timeout=self._timeout_ms,
            )

            composer.fill(
                prompt,
                timeout=self._timeout_ms,
            )

            send_button = page.locator(
                self._adapter.send_button_selector
            )

            send_button.wait_for(
                state="visible",
                timeout=self._timeout_ms,
            )

            send_button.click(
                timeout=self._timeout_ms
            )

            page.wait_for_function(
                self._adapter.send_accepted_script,
                timeout=self._timeout_ms,
            )

        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                "プロンプトの送信受付を確認できませんでした"
            ) from exc

        return True

    def send_prompt_file(self, prompt_file_path):
        """UTF-8 テキストファイルを読み込んで送信する。"""

        path = Path(prompt_file_path)

        if not path.is_file():
            raise FileNotFoundError(
                f"プロンプトファイルが存在しません: {path}"
            )

        prompt = path.read_text(encoding="utf-8")

        return self.send_prompt(prompt)


class ChatGPTSender(PlaywrightSender):
    """既存 API との互換性を維持する ChatGPT 専用 Sender。"""

    def __init__(self, session, timeout_ms=15000):
        super().__init__(
            session=session,
            adapter=ChatGPTAdapter(),
            timeout_ms=timeout_ms,
        )


__all__ = [
    "Sender",
    "PlaywrightSender",
    "ChatGPTSender",
    "CHATGPT_URL",
    "COMPOSER_SELECTOR",
    "SEND_BUTTON_SELECTOR",
    "SEND_ACCEPTED_SCRIPT",
]