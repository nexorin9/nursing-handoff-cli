"""统一数据加载模块 - 根据文件类型自动选择读取器"""

from pathlib import Path
from typing import List, Dict, Any

from .excel_reader import ExcelReader, ExcelReaderError
from .csv_reader import CSVReader, CSVReaderError
from .exceptions import (
    UnsupportedFileTypeError,
    EmptyDataError,
    FileNotFoundFriendlyError,
    DataFormatError,
)


def _raise_empty_data_error(file_path: str) -> None:
    """抛出空数据友好错误"""
    raise EmptyDataError(
        file_path=file_path,
        hint="请检查文件内容是否包含有效的表头和数据行"
    )


def _raise_data_format_error(file_path: str, reason: str) -> None:
    """抛出数据格式错误"""
    raise DataFormatError(
        message=f"数据格式错误: {reason}\n文件: {file_path}",
        hint="请确保文件格式正确，且包含有效的表头和数据"
    )


def load_nursing_records(file_path: str) -> List[Dict[str, Any]]:
    """
    加载护理记录数据，根据文件扩展名自动选择读取器

    Args:
        file_path: 文件路径，支持 .xlsx, .xls, .csv

    Returns:
        列表-of-字典格式，每行一条护理记录
        格式: [{col_name: value}, ...]

    Raises:
        FileNotFoundFriendlyError: 文件不存在
        UnsupportedFileTypeError: 不支持的文件类型
        EmptyDataError: 文件中没有数据
        DataFormatError: 数据格式错误
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundFriendlyError(
            file_path=str(path),
            supported_formats=".xlsx, .xls, .csv"
        )

    suffix = path.suffix.lower()

    if suffix in ['.xlsx', '.xls', '.xlsm']:
        return _load_excel(file_path)
    elif suffix == '.csv':
        return _load_csv(file_path)
    else:
        raise UnsupportedFileTypeError(
            f"不支持的文件类型: {suffix}\n"
            f"支持的类型: .xlsx, .xls, .csv"
        )


def _load_excel(file_path: str) -> List[Dict[str, Any]]:
    """
    从 Excel 文件加载数据

    Args:
        file_path: Excel 文件路径

    Returns:
        列表-of-字典格式的护理记录

    Raises:
        ExcelReaderError: Excel 读取错误
        EmptyDataError: 文件中没有数据
    """
    try:
        with ExcelReader(file_path) as reader:
            reader.open()
            headers = reader.get_headers()
            rows = list(reader.get_rows())

            # 检查是否为空
            if not rows or not headers:
                _raise_empty_data_error(file_path)

            # 转换为列表-of-字典格式
            result = []
            for row in rows:
                record = {}
                for i, header in enumerate(headers):
                    if i < len(row):
                        record[header] = row[i]
                    else:
                        record[header] = None
                result.append(record)

            if not result:
                _raise_empty_data_error(file_path)

            return result
    except ExcelReaderError as e:
        _raise_data_format_error(file_path, str(e))


def _load_csv(file_path: str) -> List[Dict[str, Any]]:
    """
    从 CSV 文件加载数据

    Args:
        file_path: CSV 文件路径

    Returns:
        列表-of-字典格式的护理记录

    Raises:
        CSVReaderError: CSV 读取错误
        EmptyDataError: 文件中没有数据
    """
    try:
        with CSVReader(file_path) as reader:
            reader.open()
            headers = reader.get_headers()
            rows = list(reader.get_rows())

            # 检查是否为空
            if not rows or not headers:
                _raise_empty_data_error(file_path)

            # 转换为列表-of-字典格式
            result = []
            for row in rows:
                record = {}
                for i, header in enumerate(headers):
                    if i < len(row):
                        record[header] = row[i]
                    else:
                        record[header] = None
                result.append(record)

            if not result:
                _raise_empty_data_error(file_path)

            return result
    except CSVReaderError as e:
        _raise_data_format_error(file_path, str(e))


def get_file_type(file_path: str) -> str:
    """
    获取文件类型描述

    Args:
        file_path: 文件路径

    Returns:
        文件类型描述字符串
    """
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix in ['.xlsx', '.xls', '.xlsm']:
        return "Excel"
    elif suffix == '.csv':
        return "CSV"
    else:
        return "未知"
