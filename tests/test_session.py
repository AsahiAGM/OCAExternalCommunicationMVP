"""BrowserSessionManager テストファイル。"""

import pytest
from pathlib import Path


def get_session():
    """セッションを初期化して返すヘルパー関数。"""
    session = BrowserSessionManager()
    with session:
        return session


class TestBrowserSessionManager:
    """BrowserSessionManager のテストクラス。"""

    def test_start(self):
        """start() でセッションが正常に起動する。"""
        session = BrowserSessionManager(headless=True)
        assert session.start() is session
        assert session._started is True
        assert session.sync_api is not None
        assert session.context is not None
        assert session.page is not None

    def test_double_start(self):
        """起動済みの場合、二重起動せず自身を返す。"""
        session = BrowserSessionManager(headless=True)
        result1 = session.start()
        result2 = session.start()
        assert result1 is result2 is session

    def test_close(self):
        """close() でセッションが正常に終了する。"""
        session = BrowserSessionManager(headless=True)
        session.start()
        assert session._started is True
        session.close()
        assert session._started is False
        assert session.sync_api is None
        assert session.context is None
        assert session.page is None

    def test_context_manager(self):
        """コンテキストマネージャーで正常に動作する。"""
        with BrowserSessionManager(headless=True) as session:
            assert session._started is True
            assert session.sync_api is not None
        
        #  exited context は終了済み
        assert session._started is False

    def test_context_manager_with_exception(self):
        """with ブロック内の例外は保持される。"""
        exception_raised = False
        try:
            with BrowserSessionManager(headless=True) as session:
                session.start()
                raise ValueError("テスト中の例外")
        except ValueError as e:
            exception_raised = True
            assert str(e) == "テスト中の例外"
        
        # セッションは正常に終了されるべき
        assert session._started is False

    def test_is_authenticated_callable(self):
        """is_authenticated() で Checker が Callable の場合、正常に動作する。"""
        session = BrowserSessionManager(headless=True)
        with session:
            authenticated = session.is_authenticated(lambda page: True)
            assert authenticated is True

    def test_is_authenticated_false(self):
        """is_authenticated() で False を返す Checker が指定された場合、False を返す。"""
        session = BrowserSessionManager(headless=True)
        with session:
            authenticated = session.is_authenticated(lambda page: False)
            assert authenticated is False

    def test_is_authenticated_uninitialized(self):
        """未初期化のセッションでは RuntimeError が発生する。"""
        session = BrowserSessionManager()
        with pytest.raises(RuntimeError, match="セッションが初期化されていません"):
            session.is_authenticated(lambda page: True)

    def test_is_authenticated_invalid_checker(self):
        """Invalid Checker（Callable ではない）の場合は TypeError が発生する。"""
        session = BrowserSessionManager(headless=True)
        with session:
            with pytest.raises(TypeError, match="Checker は Callable"):
                session.is_authenticated("not_a_callable")

    def test_user_data_dir_default(self):
        """user_data_dir が省略された場合、デフォルトパスを使用する。"""
        import os
        # .browser_profile ディレクトリが存在するか確認（存在しない場合はテストスキップ）
        profile_path = Path(os.path.dirname(os.path.dirname(__file__))).parent.parent / ".browser_profile"
        if not profile_path.exists():
            pytest.skip("Default user_data_dir does not exist")

        session = BrowserSessionManager()
        assert session._get_user_data_dir() == str(profile_path)

    def test_user_data_dir_custom(self):
        """カスタム user_data_dir が指定された場合、そのパスを使用する。"""
        session = BrowserSessionManager(user_data_dir="/tmp/test-browser-profile")
        assert session._get_user_data_dir() == "/tmp/test-browser-profile"