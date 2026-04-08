"""CSV 数据读取模块 - 读取护理记录 CSV 文件"""

import csv
from pathlib import Path
from typing import Any, List, Optional, Tuple, Iterator


class CSVReaderError(Exception):
    """CSV 读取相关错误的基类"""
    pass


class CSVFileNotFoundError(CSVReaderError):
    """CSV 文件不存在"""
    pass


class CSVReadError(CSVReaderError):
    """CSV 读取错误"""
    pass


class CSVReader:
    """
    CSV 文件读取器

    支持：
    - 自动推断分隔符（逗号/tab/分号）
    - 多编码支持（UTF-8, GBK, GB2312）
    - 自动检测表头行（第一行非空行）
    - 上下文管理器支持
    - 迭代器协议支持
    """

    # 支持的分隔符
    DELIMITERS = [',', '\t', ';']

    # 支持的编码
    ENCODINGS = ['utf-8', 'gbk', 'gb2312', 'utf-8-sig']

    def __init__(self, file_path: str):
        """
        初始化 CSVReader

        Args:
            file_path: CSV 文件路径
        """
        self.file_path = Path(file_path)
        self._file: Optional[Any] = None
        self._csv_reader: Optional[Any] = None
        self._headers: List[str] = []
        self._header_row_index: int = 0
        self._rows: List[Tuple] = []
        self._encoding: str = 'utf-8'
        self._delimiter: str = ','

    def open(self, delimiter: Optional[str] = None, encoding: Optional[str] = None) -> "CSVReader":
        """
        打开 CSV 文件

        Args:
            delimiter: 分隔符，如果为 None 则自动推断
            encoding: 文件编码，如果为 None 则自动检测

        Returns:
            self（支持链式调用）

        Raises:
            CSVFileNotFoundError: 文件不存在
            CSVReadError: 读取错误
        """
        if not self.file_path.exists():
            raise CSVFileNotFoundError(
                f"CSV 文件不存在: {self.file_path}\n"
                f"提示: 请检查文件路径是否正确"
            )

        # 自动检测编码
        if encoding is None:
            self._encoding = self._detect_encoding()
        else:
            self._encoding = encoding

        # 自动检测分隔符
        if delimiter is None:
            self._delimiter = self._detect_delimiter()
        else:
            self._delimiter = delimiter

        try:
            self._file = open(self.file_path, 'r', encoding=self._encoding)
        except Exception as e:
            raise CSVReadError(
                f"无法打开 CSV 文件: {self.file_path}\n"
                f"错误详情: {e}"
            )

        try:
            self._csv_reader = csv.reader(self._file, delimiter=self._delimiter)
            # 读取所有行到内存
            self._rows = list(self._csv_reader)
        except Exception as e:
            self._file.close()
            raise CSVReadError(
                f"无法解析 CSV 文件: {self.file_path}\n"
                f"错误详情: {e}"
            )

        # 自动检测表头行
        self._detect_header_row()

        return self

    def _detect_encoding(self) -> str:
        """
        自动检测文件编码

        Returns:
            检测到的编码
        """
        # 先尝试 UTF-8
        for enc in self.ENCODINGS:
            try:
                with open(self.file_path, 'r', encoding=enc) as f:
                    f.read(1024)  # 尝试读取部分内容
                return enc
            except (UnicodeDecodeError, LookupError):
                continue

        # 默认返回 UTF-8
        return 'utf-8'

    def _detect_delimiter(self) -> str:
        """
        自动推断分隔符

        通过分析第一行数据的分隔符使用情况来判断

        Returns:
            推断的分隔符
        """
        # 尝试用不同分隔符读取第一行
        first_lines = []
        try:
            for enc in self.ENCODINGS:
                try:
                    with open(self.file_path, 'r', encoding=enc) as f:
                        first_lines = [f.readline() for _ in range(5)]
                    break
                except (UnicodeDecodeError, LookupError):
                    continue
        except Exception:
            return ','  # 默认使用逗号

        # 统计每种分隔符的使用频率
        delimiter_counts = {}
        for line in first_lines:
            if not line.strip():
                continue
            for delimiter in self.DELIMITERS:
                count = line.count(delimiter)
                if count > 0:
                    delimiter_counts[delimiter] = delimiter_counts.get(delimiter, 0) + count

        if delimiter_counts:
            # 返回使用最多的分隔符
            return max(delimiter_counts, key=delimiter_counts.get)
        return ','  # 默认使用逗号

    def _detect_header_row(self) -> None:
        """
        自动检测表头行（第一个包含非空单元格的行）
        """
        self._header_row_index = 0
        for row_idx, row in enumerate(self._rows):
            # 检查该行是否有非空单元格
            if any(cell is not None and str(cell).strip() != "" for cell in row):
                self._header_row_index = row_idx
                break

        # 读取表头
        if self._rows:
            header_row = self._rows[self._header_row_index]
            self._headers = [str(cell).strip() if cell is not None else "" for cell in header_row]

    def get_headers(self) -> List[str]:
        """
        获取表头行

        Returns:
            表头列表
        """
        if not self._rows:
            raise CSVReadError("请先调用 open() 方法打开文件")
        return self._headers

    def get_header_row_index(self) -> int:
        """
        获取表头行索引（从 0 开始）

        Returns:
            表头行索引
        """
        return self._header_row_index

    def get_rows(
        self,
        min_row: Optional[int] = None,
        max_row: Optional[int] = None
    ) -> Iterator[Tuple]:
        """
        获取数据行

        Args:
            min_row: 起始行（从 0 开始，None 表示从表头下一行开始）
            max_row: 结束行（从 0 开始，None 表示到最后一行）

        Yields:
            行数据元组
        """
        if not self._rows:
            raise CSVReadError("请先调用 open() 方法打开文件")

        # 默认从表头下一行开始
        if min_row is None:
            min_row = self._header_row_index + 1

        # 处理 max_row
        if max_row is None:
            max_row = len(self._rows)

        for row_idx in range(min_row, max_row):
            if row_idx < len(self._rows):
                yield tuple(self._rows[row_idx])

    def get_row_count(self) -> int:
        """
        获取数据行数（不含表头）

        Returns:
            数据行数
        """
        if not self._rows:
            return 0
        return max(0, len(self._rows) - self._header_row_index - 1)

    def get_column_count(self) -> int:
        """
        获取列数

        Returns:
            列数
        """
        if not self._rows:
            return 0
        if self._header_row_index < len(self._rows):
            return len(self._rows[self._header_row_index])
        return 0

    def get_encoding(self) -> str:
        """
        获取检测到的文件编码

        Returns:
            编码名称
        """
        return self._encoding

    def get_delimiter(self) -> str:
        """
        获取检测到的分隔符

        Returns:
            分隔符
        """
        return self._delimiter

    def close(self) -> None:
        """关闭文件"""
        if self._file is not None:
            self._file.close()
            self._file = None
            self._csv_reader = None
            self._rows = []

    def __enter__(self) -> "CSVReader":
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """上下文管理器出口"""
        self.close()

    def __iter__(self) -> Iterator[Tuple]:
        """迭代器支持"""
        return self.get_rows()


def read_csv(file_path: str, delimiter: Optional[str] = None, encoding: Optional[str] = None) -> Tuple[List[str], Iterator[Tuple]]:
    """
    便捷函数：读取 CSV 文件

    Args:
        file_path: CSV 文件路径
        delimiter: 分隔符
        encoding: 文件编码

    Returns:
        (headers, rows) 元组
    """
    with CSVReader(file_path) as reader:
        reader.open(delimiter=delimiter, encoding=encoding)
        headers = reader.get_headers()
        rows = list(reader.get_rows())
    return headers, rows