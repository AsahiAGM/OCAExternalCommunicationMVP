"""ChatGPTへのプロンプト送信機能。"""

from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError


CHATGPT_URL = "https://chatgpt.com/"
COMPOSER_SELECTOR = '[data-testid="prompt-textarea"]'
SEND_BUTTON_SELECTOR = 'button[data-testid="send-button"]'

SEND_ACCEPTED_SCRIPT = """
() => {
    const element = document.querySelector(
        '[data-testid="prompt-textarea"]'
    );

    if (!element) {
        return false;
    }

    const content = "value" in element
        ? element.value
        : element.innerText;

    return typeof content === "string" && content.trim() === "";
}
"""


class ChatGPTSender:
    """BrowserSessionManager の Page を利用して ChatGPT へ送信する。"""

    def __init__(self, session, timeout_ms=15000):
        if (
            not isinstance(timeout_ms, int)
            or isinstance(timeout_ms, bool)
            or timeout_ms <= 0
        ):
            raise ValueError("timeout_ms は正の整数で指定してください")

        self._session = session
        self._timeout_ms = timeout_ms

    def _get_page(self):
        page = self._session.page

        if page is None:
            raise RuntimeError(
                "ブラウザセッションが開始されていません"
            )

        return page

    @staticmethod
    def _is_chatgpt_url(url):
        hostname = urlparse(url).hostname
        return hostname in ("chatgpt.com", "www.chatgpt.com")

    def open(self):
        """ChatGPT をブラウザで開く。"""

        page = self._get_page()

        if not self._is_chatgpt_url(page.url):
            try:
                page.goto(
                    CHATGPT_URL,
                    wait_until="domcontentloaded",
                    timeout=self._timeout_ms,
                )
            except PlaywrightTimeoutError as exc:
                raise RuntimeError(
                    "ChatGPT へのアクセスがタイムアウトしました"
                ) from exc

        return self

    def send_prompt(self, prompt):
        """プロンプトを入力して ChatGPT へ送信する。"""

        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError(
                "プロンプトは空でない文字列で指定してください"
            )

        page = self._get_page()

        if not self._is_chatgpt_url(page.url):
            self.open()

        try:
            composer = page.locator(COMPOSER_SELECTOR)
            composer.wait_for(
                state="visible",
                timeout=self._timeout_ms,
            )
            composer.fill(
                prompt,
                timeout=self._timeout_ms,
            )

            send_button = page.locator(SEND_BUTTON_SELECTOR)
            send_button.wait_for(
                state="visible",
                timeout=self._timeout_ms,
            )

            if not send_button.is_enabled():
                raise RuntimeError(
                    "ChatGPT の送信ボタンが無効です"
                )

            send_button.click(timeout=self._timeout_ms)

            page.wait_for_function(
                SEND_ACCEPTED_SCRIPT,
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


__all__ = ["ChatGPTSender"]