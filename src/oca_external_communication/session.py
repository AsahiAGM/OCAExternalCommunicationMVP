"""Browser Session Manager for Playwright."""

from pathlib import Path

from playwright.sync_api import sync_playwright


class BrowserSessionManager:
    """Playwright の永続ブラウザセッションを管理する。"""

    def __init__(self, user_data_dir=None, headless=False):
        self._user_data_dir = user_data_dir
        self._headless = headless
        self._playwright = None
        self._context = None
        self._page = None
        self._started = False

    @property
    def sync_api(self):
        """起動済みの Playwright オブジェクトを返す。"""
        return self._playwright

    @property
    def context(self):
        """Persistent BrowserContext を返す。"""
        return self._context

    @property
    def page(self):
        """現在の Page を返す。"""
        return self._page

    def _get_user_data_dir(self):
        """ユーザーデータディレクトリの絶対パスを返す。"""
        if self._user_data_dir is not None:
            return str(Path(self._user_data_dir).expanduser().resolve())

        project_root = Path(__file__).resolve().parents[2]
        profile_path = project_root / ".browser_profile"
        return str(profile_path)

    def start(self):
        """永続ブラウザコンテキストを起動する。"""
        if self._started:
            return self

        try:
            user_data_dir = Path(self._get_user_data_dir())
            user_data_dir.mkdir(parents=True, exist_ok=True)

            self._playwright = sync_playwright().start()

            self._context = self._playwright.chromium.launch_persistent_context(
                user_data_dir=str(user_data_dir),
                headless=self._headless,
            )

            pages = self._context.pages
            if pages:
                self._page = pages[0]
            else:
                self._page = self._context.new_page()

            self._started = True
            return self

        except Exception as exc:
            self._cleanup_after_start_failure()
            raise RuntimeError(
                f"ブラウザの初期化に失敗しました: {exc}"
            ) from exc

    def _cleanup_after_start_failure(self):
        """初期化失敗時に、取得済みリソースを逆順で解放する。"""
        if self._context is not None:
            try:
                self._context.close()
            except Exception:
                pass
            finally:
                self._context = None

        if self._playwright is not None:
            try:
                self._playwright.stop()
            except Exception:
                pass
            finally:
                self._playwright = None

        self._page = None
        self._started = False

    def close(self):
        """ブラウザセッションを終了する。"""
        errors = []

        if self._context is not None:
            try:
                self._context.close()
            except Exception as exc:
                errors.append(exc)
            finally:
                self._context = None

        if self._playwright is not None:
            try:
                self._playwright.stop()
            except Exception as exc:
                errors.append(exc)
            finally:
                self._playwright = None

        self._page = None
        self._started = False

        if errors:
            raise errors[0]

    def __enter__(self):
        """with 文への入場時にセッションを開始する。"""
        return self.start()

    def __exit__(self, exc_type, exc_val, exc_tb):
        """with 文からの退出時にセッションを終了する。"""
        if exc_type is None:
            self.close()
        else:
            try:
                self.close()
            except Exception:
                pass

        return False

    def is_authenticated(self, checker) -> bool:
        """呼び出し側から渡された checker で認証状態を判定する。"""
        if self._context is None or self._page is None:
            raise RuntimeError("セッションが初期化されていません")

        if not callable(checker):
            raise TypeError("checker は Callable である必要があります")

        result = checker(self._page)

        if not isinstance(result, bool):
            raise TypeError("checker は bool を返す必要があります")

        return result


__all__ = ["BrowserSessionManager"]