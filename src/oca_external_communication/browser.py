"""
OCA External Communication MVP - ブラウザ操作クラス。

Playwright 同期 API を使用して Chromium を起動・制御し、
指定された URL へアクセスするための最小限の実装です。
"""

from playwright.sync_api import sync_playwright, BrowserType


class BrowserOperator:
    """
    Playwright を使用したブラウザ操作クラス。

    同期 API を使用し、Chromium ブラウザを起動・制御します。
    ヘッドレスモードでの動作もサポートしています。

    Attributes:
        headless (bool): ブラウザをヘッドレスモードで起動するかどうか（デフォルト True）
        sync_api: Playwright 同期 API インスタンス
        browser_type: Chromium ブラウザタイプインスタンス
        context: BrowserContext インスタンス
        page: Page インスタンス
    """

    def __init__(self, headless=True):
        """
        クラスの初期化。

        Args:
            headless (bool): ヘッドレスモードでの起動かどうか（デフォルト True）
        """
        self.headless = headless
        self.sync_api = None
        self.browser_type = BrowserType('chromium')

    def _ensure_browser(self) -> bool:
        """
        ブラウザ、コンテキスト、ページを作成する。

        Returns:
            bool: 成功したかどうか

        Raises:
            RuntimeError: ブラウザ作成に失敗した場合
        """
        if self.sync_api is None:
            self.sync_api = sync_playwright().start()

        if self.browser_type is None:
            raise RuntimeError("BrowserType の初期化に失敗しました。")

        # Chromium を起動する
        try:
            self.browser = self.browser_type.launch(
                headless=self.headless,
                args=[
                    '--no-sandbox',
                    '--disable-dev-shm-usage',
                ]
            )
        except Exception as e:
            raise RuntimeError(f"ブラウザ起動に失敗しました: {e}")

        # BrowserContext を作成する
        try:
            self.context = self.browser.new_context()
        except Exception as e:
            # ブラウザを一度閉じる
            if hasattr(self, 'browser') and self.browser:
                try:
                    self.browser.close()
                except:
                    pass
            raise RuntimeError(f"BrowserContext の作成に失敗しました: {e}")

        # Page を作成する（個人用コンテキストで）
        try:
            self.page = self.context.new_page()
        except Exception as e:
            raise RuntimeError(f"Page の作成に失敗しました: {e}")

        return True

    def init(self) -> 'BrowserOperator':
        """
        Playwright と Chromium ブラウザを初期化する。

        Returns:
            BrowserOperator: self を返す（チェーン式呼び出しのため）

        Raises:
            RuntimeError: 初期化に失敗した場合
        """
        if self.sync_api is None:
            return self._ensure_browser()

        # sync_api が既に起動中なら、ブラウザが未作成の場合のみ再初期化
        if hasattr(self, 'browser') and not self.browser:
            return self._ensure_browser()

        return self

    def goto(self, url: str) -> 'BrowserOperator':
        """
        指定された URL へアクセスする。

        Args:
            url (str): 訪問先の URL

        Returns:
            BrowserOperator: self を返す（チェーン式呼び出しのため）

        Raises:
            RuntimeError: ブラウザが初期化されていない場合、URL アクセスに失敗した場合
            ValueError: URL が無効な場合

        Examples:
            >>> from oca_external_communication import BrowserOperator
            >>> with BrowserOperator() as op:
            ...     op.goto("https://example.com")
            ...     # ページ操作
            ...
        """
        if not hasattr(self, 'browser') or not self.browser:
            raise RuntimeError("ブラウザが初期化されていません。init() を呼び出してください。")

        try:
            self.page.goto(url)
            return self
        except Exception as e:
            raise RuntimeError(f"URL アクセスに失敗しました: {e}")

    def close(self) -> None:
        """
        すべてのリソースを解放する。

        ブラウザ、Playwright を適切に終了します。
        """
        if hasattr(self, 'browser') and self.browser:
            try:
                self.browser.close()
            except Exception:
                pass

        if hasattr(self, 'sync_api') and self.sync_api:
            try:
                self.sync_api.stop()
            except Exception:
                pass

        # リセット
        self.browser = None
        self.sync_api = None

    def __del__(self) -> None:
        """
        デストラクタ。終了時のクリーンアップを行う。

        close() メソッドを呼び出してリソースを解放します。
        """
        try:
            if hasattr(self, 'close') and callable(getattr(self, 'close')):
                self.close()
        except Exception:
            pass

    def __enter__(self) -> 'BrowserOperator':
        """
        コンテキストマネージャーの __enter__ 実装。

        Returns:
            BrowserOperator: self を返す
        """
        return self.init()

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """
        コンテキストマネージャーの __exit__ 実装。

        リソースを解放し、exc_info があればエラーを伝播させる。
        """
        if exc_type is not None:
            # エラーが発生している場合は例外を再送出
            raise exc_val
        self.close()
