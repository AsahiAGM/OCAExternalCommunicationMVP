"""Browser Session Manager for Playwright."""

from pathlib import Path
from playwright.sync_api import sync_playwright


class BrowserSessionManager:
    """管理 Playwright 永続ブラウザセッションのクラス。"""

    def __init__(self, user_data_dir=None, headless=False):
        self._playwright = None
        self._context = None
        self._page = None
        self._started = False
        self._user_data_dir = user_data_dir
        self._headless = headless

    @property
    def sync_api(self):
        return self._playwright.sync_api if self._playwright else None

    @property
    def context(self):
        return self._context

    @property
    def page(self):
        return self._page

    def _get_user_data_dir(self):
        """user_data_dir を取得。省略時はプロジェクトルートの .browser_profile/ を使用。"""
        if self._user_data_dir is not None:
            return self._user_data_dir
        
        # session.py の配置場所を基準に解決する
        # src/oca_external_communication/session.py から 3 ドットアップでプロジェクトルートへ
        base_path = Path(__file__).parent.parent.parent
        profile_path = base_path / ".browser_profile"
        
        return str(profile_path) if profile_path.exists() else None

    def start(self):
        """永続ブラウザコンテキストを起動する。"""
        if self._started:
            return self
        
        user_data_dir = self._get_user_data_dir()
        
        try:
            self._playwright = sync_playwright().start()
            
            # ユーザーデータディレクトリが存在しない場合、エラーを発生させる
            if user_data_dir is None:
                raise RuntimeError("user_data_dir を設定できません")
            
            # 永続ブラウザコンテキストを起動
            self._context = self._playwright.chromium.launch_persistent_context(
                user_data_dir=user_data_dir,
                headless=self._headless
            )
            
            # コンテキスト内に既存ページがある場合は使用し、なければ新規作成
            if self._context.pages:
                self._page = self._context.pages[0]
            else:
                self._page = self._context.new_page()
            
            self._started = True
            
            return self
            
        except Exception as e:
            # 確保済みリソースを解放する
            if self._playwright is not None:
                try:
                    self._playwright.stop()
                except Exception:
                    pass
                self._playwright = None
            
            # コンテキストが存在する場合、終了する
            if self._context is not None:
                try:
                    self._context.close()
                except Exception:
                    pass
                self._context = None
            
            # 各属性を None にする
            self._page = None
            self._started = False
            
            raise RuntimeError(f"ブラウザの初期化に失敗しました: {e}")

    def close(self):
        """永続ブラウザセッションを終了する。"""
        try:
            # Persistent BrowserContext を先に終了
            if self._context is not None:
                try:
                    self._context.close()
                except Exception:
                    pass
                self._context = None
            
            # Playwright を停止
            if self._playwright is not None:
                try:
                    self._playwright.stop()
                except Exception:
                    pass
                self._playwright = None
            
        except Exception as e:
            raise RuntimeError(f"セッションの終了中にエラーが発生しました: {e}")
        
        finally:
            # 各属性を None にする
            self._page = None
            self._context = None
            self._playwright = None
            self._started = False

    def __enter__(self):
        """コンテキストマネージャーの入口処理。"""
        return self.start()

    def __exit__(self, exc_type, exc_val, exc_tb):
        """コンテキストマネージャーの出口処理。"""
        # 例外を抑制しない（__exit__ の戻り値で制御）
        try:
            self.close()
        except Exception:
            pass
        return False

    def is_authenticated(self, checker):
        """セッションが認証されているかを確認する。"""
        # セッションが初期化されていなければ RuntimeError
        if self._context is None:
            raise RuntimeError("セッションが初期化されていません")
        
        # checker が Callable でなければ TypeError
        if not callable(checker):
            raise TypeError("checker は Callable である必要があります")
        
        try:
            return checker(self.page)
        except Exception as e:
            raise e
