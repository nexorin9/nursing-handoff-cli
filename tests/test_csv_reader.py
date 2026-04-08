"""CSV 数据读取模块的单元测试"""

import pytest
from pathlib import Path
import tempfile
import os

from nursing_handoff_cli.csv_reader import (
    CSVReader,
    CSVFileNotFoundError,
    CSVReadError,
    read_csv,
)


class TestCSVReader:
    """测试 CSVReader 类"""

    def test_open_existing_file(self):
        """测试打开存在的 CSV 文件"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        reader = CSVReader(str(sample_file))
        reader.open()
        assert reader._file is not None
        assert reader._csv_reader is not None
        reader.close()

    def test_open_nonexistent_file(self):
        """测试打开不存在的文件"""
        reader = CSVReader("/nonexistent/path/file.csv")
        with pytest.raises(CSVFileNotFoundError) as exc_info:
            reader.open()
        assert "CSV 文件不存在" in str(exc_info.value)

    def test_get_headers(self):
        """测试获取表头"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        reader = CSVReader(str(sample_file))
        reader.open()
        headers = reader.get_headers()
        assert isinstance(headers, list)
        assert len(headers) > 0
        assert "床号" in headers
        assert "患者姓名" in headers
        reader.close()

    def test_get_header_row_index(self):
        """测试获取表头行索引"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        reader = CSVReader(str(sample_file))
        reader.open()
        header_index = reader.get_header_row_index()
        assert header_index == 0  # 表头在第一行
        reader.close()

    def test_get_rows(self):
        """测试获取数据行"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        reader = CSVReader(str(sample_file))
        reader.open()
        rows = list(reader.get_rows())
        assert len(rows) == 5  # 有5条数据
        # 检查第一行数据
        first_row = rows[0]
        assert first_row[0] == "101"  # 床号
        assert first_row[1] == "张三"  # 患者姓名
        reader.close()

    def test_get_row_count(self):
        """测试获取数据行数"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        reader = CSVReader(str(sample_file))
        reader.open()
        count = reader.get_row_count()
        assert count == 5
        reader.close()

    def test_get_column_count(self):
        """测试获取列数"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        reader = CSVReader(str(sample_file))
        reader.open()
        count = reader.get_column_count()
        assert count == 13  # 13列
        reader.close()

    def test_context_manager(self):
        """测试上下文管理器"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        with CSVReader(str(sample_file)) as reader:
            reader.open()
            headers = reader.get_headers()
            assert len(headers) > 0
        # 退出上下文后应该自动关闭

    def test_iteration(self):
        """测试迭代器协议"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        reader = CSVReader(str(sample_file))
        reader.open()

        rows = []
        for row in reader:
            rows.append(row)

        assert len(rows) == 5
        reader.close()

    def test_detect_delimiter_comma(self):
        """测试逗号分隔符检测"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        reader = CSVReader(str(sample_file))
        reader.open()
        assert reader.get_delimiter() == ','
        reader.close()

    def test_detect_delimiter_tab(self):
        """测试 Tab 分隔符检测"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("床号\t患者姓名\t性别\n")
            f.write("101\t张三\t男\n")
            temp_path = f.name

        try:
            reader = CSVReader(temp_path)
            reader.open()
            assert reader.get_delimiter() == '\t'
            reader.close()
        finally:
            os.unlink(temp_path)

    def test_detect_encoding_utf8(self):
        """测试 UTF-8 编码检测"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        reader = CSVReader(str(sample_file))
        reader.open()
        # 默认应该是 UTF-8 或 UTF-8-SIG
        assert reader.get_encoding() in ['utf-8', 'utf-8-sig']
        reader.close()

    def test_explicit_delimiter(self):
        """测试显式指定分隔符"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        reader = CSVReader(str(sample_file))
        reader.open(delimiter=';')
        assert reader.get_delimiter() == ';'
        reader.close()

    def test_explicit_encoding(self):
        """测试显式指定编码"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        reader = CSVReader(str(sample_file))
        reader.open(encoding='utf-8')
        assert reader.get_encoding() == 'utf-8'
        reader.close()

    def test_get_rows_with_min_max(self):
        """测试指定范围的行获取"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        reader = CSVReader(str(sample_file))
        reader.open()
        rows = list(reader.get_rows(min_row=1, max_row=3))
        assert len(rows) == 2  # 应该只有2行
        reader.close()


class TestConvenienceFunction:
    """测试便捷函数"""

    def test_read_csv(self):
        """测试 read_csv 便捷函数"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        headers, rows = read_csv(str(sample_file))

        assert isinstance(headers, list)
        assert len(headers) > 0
        assert isinstance(rows, list)
        assert len(rows) == 5

    def test_read_csv_with_delimiter(self):
        """测试指定分隔符读取"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        headers, rows = read_csv(str(sample_file), delimiter=',')

        assert "床号" in headers
        assert len(rows) == 5

    def test_read_csv_with_encoding(self):
        """测试指定编码读取"""
        sample_file = Path(__file__).parent.parent / "data" / "sample" / "sample_nursing_record.csv"
        headers, rows = read_csv(str(sample_file), encoding='utf-8')

        assert "床号" in headers
        assert len(rows) == 5


class TestErrorHandling:
    """测试错误处理"""

    def test_get_headers_before_open(self):
        """测试在 open 之前调用 get_headers"""
        reader = CSVReader("/some/path.csv")
        with pytest.raises(CSVReadError) as exc_info:
            reader.get_headers()
        assert "请先调用 open()" in str(exc_info.value)

    def test_get_rows_before_open(self):
        """测试在 open 之前调用 get_rows"""
        reader = CSVReader("/some/path.csv")
        with pytest.raises(CSVReadError) as exc_info:
            list(reader.get_rows())
        assert "请先调用 open()" in str(exc_info.value)

    def test_close_without_open(self):
        """测试未 open 就 close"""
        reader = CSVReader("/some/path.csv")
        reader.close()  # 不应该抛出异常

    def test_invalid_delimiter(self):
        """测试无效的分隔符（空字符串）"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("床号,患者姓名\n")
            f.write("101,张三\n")
            temp_path = f.name

        try:
            reader = CSVReader(temp_path)
            # 空字符串作为分隔符会抛出 CSVReadError（这是正确的行为）
            with pytest.raises(CSVReadError) as exc_info:
                reader.open(delimiter='')
            assert "delimiter" in str(exc_info.value)
            reader.close()
        finally:
            os.unlink(temp_path)


class TestGBKEncoding:
    """测试 GBK 编码支持"""

    def test_read_gbk_csv(self):
        """测试读取 GBK 编码的 CSV 文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='gbk') as f:
            f.write("床号,患者姓名,性别\n")
            f.write("101,张三,男\n")
            f.write("102,李四,女\n")
            temp_path = f.name

        try:
            reader = CSVReader(temp_path)
            reader.open()
            headers = reader.get_headers()
            assert "床号" in headers
            rows = list(reader.get_rows())
            assert len(rows) == 2
            reader.close()
        finally:
            os.unlink(temp_path)

    def test_read_gb2312_csv(self):
        """测试读取 GB2312 编码的 CSV 文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='gb2312') as f:
            f.write("床号,患者姓名,性别\n")
            f.write("101,张三,男\n")
            f.write("102,李四,女\n")
            temp_path = f.name

        try:
            reader = CSVReader(temp_path)
            reader.open()
            headers = reader.get_headers()
            assert "床号" in headers
            rows = list(reader.get_rows())
            assert len(rows) == 2
            reader.close()
        finally:
            os.unlink(temp_path)