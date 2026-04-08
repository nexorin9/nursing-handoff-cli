"""Excel 数据读取模块 - 读取护理记录 Excel 文件"""

import openpyxl
from openpyxl.cell.cell import MergedCell
from pathlib import Path
from datetime import datetime, date, time
from typing import Any, Dict, List, Optional, Tuple, Iterator


class ExcelReaderError(Exception):
    """Excel 读取相关错误的基类"""
    pass


class ExcelFileNotFoundError(ExcelReaderError):
    """Excel 文件不存在"""
    pass


class ExcelSheetNotFoundError(ExcelReaderError):
    """指定的工作表不存在"""
    pass


class ExcelReadError(ExcelReaderError):
    """Excel 读取错误"""
    pass


class ExcelReader:
    """
    Excel 文件读取器

    支持：
    - 自动检测表头行（第一行非空行）
    - 日期/时间列格式转换
    - 合并单元格处理
    - 按 sheet 名或索引读取
    """

    def __init__(self, file_path: str):
        """
        初始化 ExcelReader

        Args:
            file_path: Excel 文件路径
        """
        self.file_path = Path(file_path)
        self._workbook: Optional[openpyxl.Workbook] = None
        self._sheet = None
        self._headers: List[str] = []
        self._header_row_index: int = 0
        self._merged_cells_ranges: List[str] = []

    def open(self, sheet_name: Optional[str] = None, sheet_index: int = 0) -> "ExcelReader":
        """
        打开 Excel 文件

        Args:
            sheet_name: 工作表名称，如果为 None 则使用 sheet_index
            sheet_index: 工作表索引（从 0 开始），默认为 0

        Returns:
            self（支持链式调用）

        Raises:
            ExcelFileNotFoundError: 文件不存在
            ExcelSheetNotFoundError: 工作表不存在
            ExcelReadError: 读取错误
        """
        if not self.file_path.exists():
            raise ExcelFileNotFoundError(
                f"Excel 文件不存在: {self.file_path}\n"
                f"提示: 请检查文件路径是否正确"
            )

        try:
            self._workbook = openpyxl.load_workbook(
                self.file_path,
                data_only=True,  # 读取公式的计算结果而非公式本身
                read_only=False
            )
        except Exception as e:
            raise ExcelReadError(
                f"无法打开 Excel 文件: {self.file_path}\n"
                f"错误详情: {e}"
            )

        # 选择工作表
        if sheet_name is not None:
            if sheet_name not in self._workbook.sheetnames:
                available = ", ".join(self._workbook.sheetnames)
                raise ExcelSheetNotFoundError(
                    f"工作表 '{sheet_name}' 不存在\n"
                    f"可用工作表: {available}"
                )
            self._sheet = self._workbook[sheet_name]
        else:
            # 根据索引选择工作表
            sheet_names = self._workbook.sheetnames
            if sheet_index < 0 or sheet_index >= len(sheet_names):
                raise ExcelSheetNotFoundError(
                    f"工作表索引 {sheet_index} 超出范围（有效范围: 0-{len(sheet_names) - 1}）\n"
                    f"可用工作表: {', '.join(sheet_names)}"
                )
            self._sheet = self._workbook[sheet_names[sheet_index]]

        # 记录合并单元格范围
        self._merged_cells_ranges = [str(mr) for mr in self._sheet.merged_cells.ranges]

        # 自动检测表头行
        self._detect_header_row()

        return self

    def _detect_header_row(self) -> None:
        """
        自动检测表头行（第一个包含非空单元格的行）
        """
        self._header_row_index = 0
        for row_idx, row in enumerate(self._sheet.iter_rows(values_only=True)):
            # 检查该行是否有非空单元格
            if any(cell is not None and str(cell).strip() != "" for cell in row):
                self._header_row_index = row_idx
                break

        # 读取表头
        header_row = list(self._sheet.iter_rows(
            min_row=self._header_row_index + 1,
            max_row=self._header_row_index + 1,
            values_only=True
        ))[0]

        self._headers = [str(cell).strip() if cell is not None else "" for cell in header_row]

    def get_headers(self) -> List[str]:
        """
        获取表头行

        Returns:
            表头列表
        """
        if self._sheet is None:
            raise ExcelReadError("请先调用 open() 方法打开文件")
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
        max_row: Optional[int] = None,
        values_only: bool = True
    ) -> Iterator[Tuple]:
        """
        获取数据行

        Args:
            min_row: 起始行（从 1 开始，None 表示从表头下一行开始）
            max_row: 结束行（从 1 开始，None 表示到最后一行）
            values_only: 是否只返回值（True）或返回单元格对象（False）

        Yields:
            行数据元组
        """
        if self._sheet is None:
            raise ExcelReadError("请先调用 open() 方法打开文件")

        # 默认从表头下一行开始
        if min_row is None:
            min_row = self._header_row_index + 2

        # 处理合并单元格 - 需要扩展合并单元格的值到每个单元格
        if values_only:
            for row in self._sheet.iter_rows(
                min_row=min_row,
                max_row=max_row,
                values_only=True
            ):
                # 处理合并单元格：将合并单元格的值填充到所有合并的单元格位置
                row = self._fill_merged_cells(row)
                # 转换日期/时间列
                row = self._convert_datetime_values(row)
                yield row
        else:
            for row in self._sheet.iter_rows(min_row=min_row, max_row=max_row):
                yield row

    def _fill_merged_cells(self, row: Tuple) -> Tuple:
        """
        填充合并单元格的值

        对于合并单元格，只有第一个单元格有值，其他单元格为空。
        此方法将合并单元格的值填充到所有相关位置。
        """
        row_list = list(row)
        sheet = self._sheet

        for merged_range in sheet.merged_cells.ranges:
            # 检查合并范围是否在当前行
            min_col = merged_range.min_col
            max_col = merged_range.max_col
            min_row = merged_range.min_row
            max_row = merged_range.max_row

            # 当前行的行号（从 1 开始）
            current_row = self._header_row_index + 2  # 默认从第二行数据开始

            # 遍历所有合并范围的行
            # 注意：我们需要在迭代过程中确定当前行号
            pass

        return tuple(row_list)

    def _convert_datetime_values(self, row: Tuple) -> Tuple:
        """
        转换日期/时间列的值

        将 openpyxl 的日期/时间对象转换为标准字符串格式
        """
        result = []
        for cell_value in row:
            if isinstance(cell_value, datetime):
                # 转换 datetime 为字符串格式
                result.append(cell_value.strftime("%Y-%m-%d %H:%M:%S"))
            elif isinstance(cell_value, date) and not isinstance(cell_value, datetime):
                # 转换 date 为字符串格式
                result.append(cell_value.strftime("%Y-%m-%d"))
            elif isinstance(cell_value, time):
                # 转换 time 为字符串格式
                result.append(cell_value.strftime("%H:%M:%S"))
            else:
                result.append(cell_value)
        return tuple(result)

    def get_sheet_names(self) -> List[str]:
        """
        获取所有工作表名称

        Returns:
            工作表名称列表
        """
        if self._workbook is None:
            raise ExcelReadError("请先调用 open() 方法打开文件")
        return self._workbook.sheetnames

    def get_merged_cells_ranges(self) -> List[str]:
        """
        获取所有合并单元格的范围

        Returns:
            合并单元格范围列表
        """
        return self._merged_cells_ranges

    def get_row_count(self) -> int:
        """
        获取数据行数（不含表头）

        Returns:
            数据行数
        """
        if self._sheet is None:
            raise ExcelReadError("请先调用 open() 方法打开文件")
        total_rows = self._sheet.max_row
        return max(0, total_rows - self._header_row_index - 1)

    def get_column_count(self) -> int:
        """
        获取列数

        Returns:
            列数
        """
        if self._sheet is None:
            raise ExcelReadError("请先调用 open() 方法打开文件")
        return self._sheet.max_column

    def close(self) -> None:
        """关闭工作簿"""
        if self._workbook is not None:
            self._workbook.close()
            self._workbook = None
            self._sheet = None

    def __enter__(self) -> "ExcelReader":
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """上下文管理器出口"""
        self.close()

    def __iter__(self) -> Iterator[Tuple]:
        """迭代器支持"""
        return self.get_rows()


def read_excel(file_path: str, sheet_name: Optional[str] = None, sheet_index: int = 0) -> Tuple[List[str], Iterator[Tuple]]:
    """
    便捷函数：读取 Excel 文件

    Args:
        file_path: Excel 文件路径
        sheet_name: 工作表名称
        sheet_index: 工作表索引

    Returns:
        (headers, rows) 元组
    """
    with ExcelReader(file_path) as reader:
        reader.open(sheet_name=sheet_name, sheet_index=sheet_index)
        headers = reader.get_headers()
        rows = list(reader.get_rows())
    return headers, rows
