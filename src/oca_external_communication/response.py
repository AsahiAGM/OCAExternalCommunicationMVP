"""人間が保存した外部AI回答を読み込む機能。"""

from pathlib import Path


class ManualResponseInput:
    """UTF-8テキストファイルから外部AIの回答を読み込む。"""

    def read_response(self, response_file_path):
        """回答ファイルを読み込み、回答文字列を返す。

        Args:
            response_file_path: 回答ファイルのパス。

        Returns:
            str: 読み込んだ回答文字列。

        Raises:
            FileNotFoundError: ファイルが存在しない場合。
            IsADirectoryError: 指定パスがディレクトリの場合。
            ValueError: ファイルが空、またはUTF-8として不正な場合。
        """
        path = Path(response_file_path)

        if path.is_dir():
            raise IsADirectoryError(
                f"回答ファイルのパスにディレクトリが指定されています: {path}"
            )

        try:
            with path.open(
                "r",
                encoding="utf-8",
                newline=None,
            ) as file:
                response = file.read()

        except UnicodeDecodeError as exc:
            raise ValueError(
                "回答ファイルは正しいUTF-8形式である必要があります"
            ) from exc

        if not response.strip():
            raise ValueError("回答ファイルが空です")

        return response


__all__ = ["ManualResponseInput"]