"""
OCA External Communication MVP - ブラウザ操作クラス。

Playwright Sync API を使用して Chromium を起動・制御し、
指定された URL へアクセスするための最小限の実装です。
"""

from playwright.sync_api import sync_playwright


class BrowserOperator:
    """
    Playwright Sync API を使用したブラウザ操作クラス。

    BrowserOperator は以下のリソースを管理する。

    - Playwright
    - Browser
    - BrowserContext
    - Page

    リソースの解放は close() またはコンテキストマネージャーで行う。
    """

    def __init__(self, headless: bool = True):
        """
        BrowserOperator を初期化する。

        この段階では Playwright や Chromium を起動しない。

        Args:
            headless: Chromium をヘッドレスモードで起動するかどうか。
        """
        self.headless = headless

        self.sync_api = None
        self.browser = None
        self.context = None
        self.page = None

    def init(self) -> "BrowserOperator":
        """
        Playwright、Chromium、BrowserContext、Page を初期化する。

        すでに正常に初期化されている場合は、再初期化せず self を返す。

        Returns:
            BrowserOperator: 自身のインスタンス。

        Raises:
            RuntimeError: 初期化に失敗した場合。
        """
        if (
            self.sync_api is not None
            and self.browser is not None
            and self.context is not None
            and self.page is not None
        ):
            return self

        try:
            self.sync_api = sync_playwright().start()

            self.browser = self.sync_api.chromium.launch(
                headless=self.headless
            )

            self.context = self.browser.new_context()

            self.page = self.context.new_page()

            return self

        except Exception as exc:
            self._release_resources(suppress_errors=True)

            raise RuntimeError(
                f"ブラウザの初期化に失敗しました: {exc}"
            ) from exc

    def goto(self, url: str) -> "BrowserOperator":
        """
        指定された URL へアクセスする。

        Args:
            url: アクセス先 URL。

        Returns:
            BrowserOperator: 自身のインスタンス。

        Raises:
            ValueError: URL が文字列でない、または空の場合。
            RuntimeError: ブラウザ未初期化、またはアクセスに失敗した場合。
        """
        if not isinstance(url, str) or not url.strip():
            raise ValueError("URL は空でない文字列で指定してください。")

        if self.page is None:
            raise RuntimeError(
                "ブラウザが初期化されていません。init() を呼び出してください。"
            )

        try:
            self.page.goto(url)
            return self

        except Exception as exc:
            raise RuntimeError(
                f"URL へのアクセスに失敗しました: {exc}"
            ) from exc

    def _release_resources(self, suppress_errors: bool) -> None:
        """
        確保済みリソースを逆順に解放する内部メソッド。

        途中の解放処理が失敗しても、残りのリソース解放を試みる。

        Args:
            suppress_errors:
                True の場合、解放時の例外を外部へ送出しない。
                初期化失敗時の元の例外を保持するために使用する。
        """
        errors = []

        resources = [
            (self.context, "close"),
            (self.browser, "close"),
            (self.sync_api, "stop"),
        ]

        for resource, method_name in resources:
            if resource is None:
                continue

            try:
                getattr(resource, method_name)()
            except Exception as exc:
                errors.append(exc)

        self.page = None
        self.context = None
        self.browser = None
        self.sync_api = None

        if errors and not suppress_errors:
            raise errors[0]

    def close(self) -> None:
        """
        BrowserContext、Browser、Playwright を終了する。

        すでに終了している場合も安全に呼び出せる。

        あるリソースの終了に失敗しても、残りのリソースの終了を試みる。
        """
        self._release_resources(suppress_errors=False)

    def __enter__(self) -> "BrowserOperator":
        """
        with 文に入る際にブラウザを初期化する。
        """
        return self.init()

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        """
        with 文を抜ける際にリソースを解放する。

        通常終了時:
            close() を実行する。

        with 文の内部で例外が発生した場合:
            リソース解放を試み、元の例外を伝播させる。
            リソース解放時の例外によって元の例外を隠さない。

        Returns:
            False: with 文内部の例外を抑制しない。
        """
        if exc_type is None:
            self.close()
        else:
            self._release_resources(suppress_errors=True)

        return False
