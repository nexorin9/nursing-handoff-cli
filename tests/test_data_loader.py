"""数据加载模块的单元测试"""

import pytest
from pathlib import Path
import tempfile
import os

from nursing_handoff_cli.data_loader import (
    load_nursing_records,
    UnsupportedFileTypeError,
    get_file_type,
)
from nursing_handoff_cli.exceptions import (
    DataLoaderError,
    DataLoadError,
    FileNotFoundFriendlyError,
)


class TestLoadNursingRecords:
    """测试 load_nursing_records 函数"""

    def test_load_excel_file(self):
        """测试加载 Excel 文件"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        records = load_nursing_records(str(sample_file))

        assert isinstance(records, list)
        assert len(records) == 5  # 5条数据

        # 检查第一条记录
        first_record = records[0]
        assert isinstance(first_record, dict)
        assert "床号" in first_record
        assert "患者姓名" in first_record
        # Excel 返回数值类型
        assert first_record["床号"] == 101
        assert first_record["患者姓名"] == "张三"

    def test_load_csv_file(self):
        """测试加载 CSV 文件"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        records = load_nursing_records(str(sample_file))

        assert isinstance(records, list)
        assert len(records) == 5  # 5条数据

        # 检查第一条记录
        first_record = records[0]
        assert isinstance(first_record, dict)
        assert "床号" in first_record
        assert "患者姓名" in first_record
        assert first_record["床号"] == "101"
        assert first_record["患者姓名"] == "张三"

    def test_load_nonexistent_file(self):
        """测试加载不存在的文件"""
        with pytest.raises(FileNotFoundFriendlyError) as exc_info:
            load_nursing_records("/nonexistent/path/file.xlsx")
        assert "文件不存在" in str(exc_info.value)

    def test_load_unsupported_file_type(self):
        """测试加载不支持的文件类型"""
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as f:
            temp_path = f.name

        try:
            with pytest.raises(UnsupportedFileTypeError) as exc_info:
                load_nursing_records(temp_path)
            assert "不支持的文件类型" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_excel_file_missing(self):
        """测试 Excel 文件不存在错误"""
        with pytest.raises(FileNotFoundFriendlyError) as exc_info:
            load_nursing_records("/nonexistent/file.xlsx")
        assert "文件不存在" in str(exc_info.value)

    def test_csv_file_missing(self):
        """测试 CSV 文件不存在错误"""
        with pytest.raises(FileNotFoundFriendlyError) as exc_info:
            load_nursing_records("/nonexistent/file.csv")
        assert "文件不存在" in str(exc_info.value)


class TestGetFileType:
    """测试 get_file_type 函数"""

    def test_get_file_type_xlsx(self):
        """测试获取 .xlsx 文件类型"""
        assert get_file_type("test.xlsx") == "Excel"

    def test_get_file_type_xls(self):
        """测试获取 .xls 文件类型"""
        assert get_file_type("test.xls") == "Excel"

    def test_get_file_type_csv(self):
        """测试获取 .csv 文件类型"""
        assert get_file_type("test.csv") == "CSV"

    def test_get_file_type_unknown(self):
        """测试获取未知文件类型"""
        assert get_file_type("test.txt") == "未知"
        assert get_file_type("test.json") == "未知"


class TestDataLoaderErrorHierarchy:
    """测试错误类层次结构"""

    def test_unsupported_file_type_is_data_loader_error(self):
        """测试 UnsupportedFileTypeError 是 DataLoaderError 的子类"""
        assert issubclass(UnsupportedFileTypeError, DataLoaderError)

    def test_data_load_error_is_data_loader_error(self):
        """测试 DataLoadError 是 DataLoaderError 的子类"""
        assert issubclass(DataLoadError, DataLoaderError)


class TestUnifiedOutputFormat:
    """测试统一输出格式"""

    def test_excel_output_format(self):
        """测试 Excel 文件输出格式"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        records = load_nursing_records(str(sample_file))

        # 验证输出是列表
        assert isinstance(records, list)

        # 验证每条记录是字典
        for record in records:
            assert isinstance(record, dict)

        # 验证所有记录有相同的键
        if records:
            first_keys = set(records[0].keys())
            for record in records:
                assert set(record.keys()) == first_keys

    def test_csv_output_format(self):
        """测试 CSV 文件输出格式"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        records = load_nursing_records(str(sample_file))

        # 验证输出是列表
        assert isinstance(records, list)

        # 验证每条记录是字典
        for record in records:
            assert isinstance(record, dict)

        # 验证所有记录有相同的键
        if records:
            first_keys = set(records[0].keys())
            for record in records:
                assert set(record.keys()) == first_keys

    def test_all_columns_present(self):
        """测试所有列都存在于输出中"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        records = load_nursing_records(str(sample_file))

        # Excel 文件的实际列名
        expected_columns = ["床号", "患者姓名", "性别", "年龄", "入院日期",
                           "诊断", "护理级别", "体温(℃)", "脉搏(次/分)", "血压(mmHg)",
                           "特殊医嘱", "待办事项", "备注"]

        for record in records:
            for col in expected_columns:
                assert col in record, f"列 '{col}' 不在记录中"
