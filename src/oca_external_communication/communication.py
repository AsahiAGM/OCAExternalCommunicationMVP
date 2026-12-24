"""外部AI通信機能の統合インターフェース。"""

from .response import ManualResponseInput
from .sender import ChatGPTSender
from .session import BrowserSessionManager


class ExternalAICommunication:
    """外部AIへの送信と手動回答入力を統合する。"""

    def __init__(self, session=None):
        self._session = (
            session
            if session is not None
            else BrowserSessionManager()
        )

        self._sender = ChatGPTSender(self._session)
        self._response_input = ManualResponseInput()

    def start(self):
        """ブラウザセッションを開始する。"""
        self._session.start()
        return self

    def send_prompt(self, prompt):
        """外部AIへプロンプトを送信する。"""
        return self._sender.send_prompt(prompt)

    def read_response(self, response_file_path):
        """人間が保存した回答ファイルを読み込む。"""
        return self._response_input.read_response(
            response_file_path
        )

    def close(self):
        """ブラウザセッションを終了する。"""
        self._session.close()

    def __enter__(self):
        """Context Manager開始処理。"""
        return self.start()

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context Manager終了処理。"""
        return self._session.__exit__(
            exc_type,
            exc_val,
            exc_tb,
        )


__all__ = ["ExternalAICommunication"]
