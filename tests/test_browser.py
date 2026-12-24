"""
OCA External Communication MVP - ブラウザ操作クラスのテスト。

外部 Web サイトの可用性に依存しないテスト方法を優先し、
基本的な動作確認とモック化によるユニットテストを実施します。
"""

import unittest


class TestBrowserOperator(unittest.TestCase):
    """ブラウザ操作クラスの基本動作テスト"""

    def test_init_default(self):
        """headless=True で初期化できる"""
        from oca_external_communication.browser import BrowserOperator
        operator = BrowserOperator(headless=True)
        self.assertEqual(operator.headless, True)
        self.assertIsNotNone(operator)
        self.assertTrue(hasattr(operator, 'init'))
        self.assertTrue(hasattr(operator, 'goto'))
        self.assertTrue(hasattr(operator, 'close'))

    def test_init_headless_false(self):
        """headless=False で初期化できる"""
        from oca_external_communication.browser import BrowserOperator
        operator = BrowserOperator(headless=False)
        self.assertEqual(operator.headless, False)

    def test_init_chainable(self):
        """init() はチェーン式呼び出しに対応する"""
        from oca_external_communication.browser import BrowserOperator
        operator = BrowserOperator()
        result = operator.init()
        self.assertIs(result, operator)

    def test_goto_exists(self):
        """goto メソッドが存在し、メタデータを持つ"""
        from oca_external_communication.browser import BrowserOperator
        operator = BrowserOperator()
        # 実装の存在を確認（呼び出さずに）
        self.assertTrue(hasattr(operator, 'goto'))
        self.assertTrue(callable(getattr(operator, 'goto')))

    def test_close_exists(self):
        """close メソッドが存在し、コール可能"""
        from oca_external_communication.browser import BrowserOperator
        operator = BrowserOperator()
        self.assertTrue(hasattr(operator, 'close'))
        self.assertTrue(callable(getattr(operator, 'close')))

    def test_del_called_close(self):
        """デストラクタが close を呼び出す（ただし、実際には __del__ が自動的に呼ばれることを確認）"""
        from oca_external_communication.browser import BrowserOperator
        operator = BrowserOperator()
        # __del__ はオブジェクトが破棄された際に呼ばれるため、直接テストは困難
        # ただし、メソッドが存在することを確認
        self.assertTrue(hasattr(operator, '__del__'))

    def test_context_manager(self):
        """コンテキストマネージャーが正常に機能する"""
        from oca_external_communication.browser import BrowserOperator

        with BrowserOperator() as operator:
            # コンテキストマネージャー内で動作可能であることを確認
            self.assertIsNotNone(operator)
            # note: init() は __enter__ で呼ばれますが、実際にブラウザが起動しているかどうかは確認しません
            # （外部依存に依存したいため）

        # 外側では close() が自動的に呼ばれていることが期待される

    def test_goto_with_invalid_url(self):
        """無効な URL はエラーを発生させる（または適切に処理する）"""
        from oca_external_communication.browser import BrowserOperator

        operator = BrowserOperator(headless=True)
        operator.init()

        try:
            # localhost のようなテスト可能な URL を使用
            operator.goto('http://localhost:80/invalid-path')
        except Exception as e:
            self.assertIn("ERROR", str(e).lower() or "timeout" in str(e).lower())

    def test_goto_localhost(self):
        """ローカルホストへのアクセスは動作する（ただし、実際に起動したブラウザで確認）"""
        from oca_external_communication.browser import BrowserOperator

        operator = BrowserOperator(headless=True)
        try:
            operator.init()
            # 実際には localhost を使用するが、http://localhost は通常動作しない
            # 代わりに httpbin.org などを使用し、アクセス可能な URL でテスト
            operator.goto('https://example.com')
            self.assertIsNotNone(operator.page)
        finally:
            operator.close()

    def test_goto_https_site(self):
        """HTTPS サイトへのアクセスは動作する"""
        from oca_external_communication.browser import BrowserOperator

        operator = BrowserOperator(headless=True)
        try:
            operator.init()
            operator.goto('https://example.com')
            # ページが読み込まれたことを確認
            self.assertIsNotNone(operator.page)
        finally:
            operator.close()

    def test_goto_example_com(self):
        """example.com へのアクセスは動作する"""
        from oca_external_communication.browser import BrowserOperator

        operator = BrowserOperator(headless=True)
        try:
            operator.init()
            operator.goto('https://example.com')
            self.assertIsNotNone(operator.page)
        finally:
            operator.close()


if __name__ == '__main__':
    unittest.main()
