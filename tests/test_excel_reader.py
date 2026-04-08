"""Excel 数据读取模块的单元测试"""

import pytest
from pathlib import Path
import tempfile
import os

from nursing_handoff_cli.excel_reader import (
    ExcelReader,
    ExcelFileNotFoundError,
    ExcelSheetNotFoundError,
    ExcelReadError,
    read_excel,
)


class TestExcelReader:
    """测试 ExcelReader 类"""

    def test_open_existing_file(self):
        """测试打开存在的 Excel 文件"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        reader = ExcelReader(str(sample_file))
        reader.open()
        assert reader._workbook is not None
        assert reader._sheet is not None
        reader.close()

    def test_open_nonexistent_file(self):
        """测试打开不存在的文件"""
        reader = ExcelReader("/nonexistent/path/file.xlsx")
        with pytest.raises(ExcelFileNotFoundError) as exc_info:
            reader.open()
        assert "Excel 文件不存在" in str(exc_info.value)

    def test_open_invalid_sheet_name(self):
        """测试打开不存在的工作表"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        reader = ExcelReader(str(sample_file))
        reader.open()
        with pytest.raises(ExcelSheetNotFoundError) as exc_info:
            reader.open(sheet_name="不存在的工作表")
        assert "不存在的工作表" in str(exc_info.value)
        reader.close()

    def test_open_invalid_sheet_index(self):
        """测试使用无效的工作表索引"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        reader = ExcelReader(str(sample_file))
        reader.open()
        with pytest.raises(ExcelSheetNotFoundError) as exc_info:
            reader.open(sheet_index=99)
        assert "超出范围" in str(exc_info.value)
        reader.close()

    def test_get_headers(self):
        """测试获取表头"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        reader = ExcelReader(str(sample_file))
        reader.open()
        headers = reader.get_headers()
        assert isinstance(headers, list)
        assert len(headers) > 0
        assert "床号" in headers
        assert "患者姓名" in headers
        reader.close()

    def test_get_header_row_index(self):
        """测试获取表头行索引"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        reader = ExcelReader(str(sample_file))
        reader.open()
        header_index = reader.get_header_row_index()
        assert header_index == 0  # 表头在第一行
        reader.close()

    def test_get_rows(self):
        """测试获取数据行"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        reader = ExcelReader(str(sample_file))
        reader.open()
        rows = list(reader.get_rows())
        assert len(rows) == 5  # 有5条数据
        # 检查第一行数据
        first_row = rows[0]
        assert first_row[0] == 101  # 床号
        assert first_row[1] == "张三"  # 患者姓名
        reader.close()

    def test_get_row_count(self):
        """测试获取数据行数"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        reader = ExcelReader(str(sample_file))
        reader.open()
        count = reader.get_row_count()
        assert count == 5
        reader.close()

    def test_get_column_count(self):
        """测试获取列数"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        reader = ExcelReader(str(sample_file))
        reader.open()
        count = reader.get_column_count()
        assert count == 13  # 13列
        reader.close()

    def test_get_sheet_names(self):
        """测试获取工作表名称列表"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        reader = ExcelReader(str(sample_file))
        reader.open()
        names = reader.get_sheet_names()
        assert "护理记录" in names
        reader.close()

    def test_context_manager(self):
        """测试上下文管理器"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        with ExcelReader(str(sample_file)) as reader:
            reader.open()
            headers = reader.get_headers()
            assert len(headers) > 0
        # 退出上下文后应该自动关闭

    def test_datetime_conversion(self):
        """测试日期时间转换"""
        # 创建包含日期的临时 Excel 文件
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            temp_path = f.name

        try:
            import openpyxl
            from datetime import datetime

            wb = openpyxl.Workbook()
            ws = wb.active
            ws["A1"] = "日期"
            ws["A2"] = datetime(2026, 4, 8, 10, 30, 0)
            wb.save(temp_path)

            reader = ExcelReader(temp_path)
            reader.open()
            rows = list(reader.get_rows())
            # 日期应该被转换为字符串格式
            assert "2026-04-08 10:30:00" in rows[0]
            reader.close()
        finally:
            os.unlink(temp_path)

    def test_iteration(self):
        """测试迭代器协议"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        reader = ExcelReader(str(sample_file))
        reader.open()

        rows = []
        for row in reader:
            rows.append(row)

        assert len(rows) == 5
        reader.close()


class TestConvenienceFunction:
    """测试便捷函数"""

    def test_read_excel(self):
        """测试 read_excel 便捷函数"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        headers, rows = read_excel(str(sample_file))

        assert isinstance(headers, list)
        assert len(headers) > 0
        assert isinstance(rows, list)
        assert len(rows) == 5

    def test_read_excel_with_sheet_name(self):
        """测试按工作表名读取"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        headers, rows = read_excel(str(sample_file), sheet_name="护理记录")

        assert "床号" in headers
        assert len(rows) == 5

    def test_read_excel_with_sheet_index(self):
        """测试按工作表索引读取"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        headers, rows = read_excel(str(sample_file), sheet_index=0)

        assert "床号" in headers
        assert len(rows) == 5


class TestErrorHandling:
    """测试错误处理"""

    def test_get_headers_before_open(self):
        """测试在 open 之前调用 get_headers"""
        reader = ExcelReader("/some/path.xlsx")
        with pytest.raises(ExcelReadError) as exc_info:
            reader.get_headers()
        assert "请先调用 open()" in str(exc_info.value)

    def test_get_rows_before_open(self):
        """测试在 open 之前调用 get_rows"""
        reader = ExcelReader("/some/path.xlsx")
        with pytest.raises(ExcelReadError) as exc_info:
            list(reader.get_rows())
        assert "请先调用 open()" in str(exc_info.value)

    def test_open_twice(self):
        """测试重复打开文件"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.xlsx"
        reader = ExcelReader(str(sample_file))
        reader.open()
        reader.open()  # 应该可以重复调用
        reader.close()

    def test_close_without_open(self):
        """测试未 open 就 close"""
        reader = ExcelReader("/some/path.xlsx")
        reader.close()  # 不应该抛出异常
