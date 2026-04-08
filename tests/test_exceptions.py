"""异常类模块测试"""

from nursing_handoff_cli.exceptions import (
    NursingHandoffError,
    FileNotFoundFriendlyError,
    DataFormatError,
    EmptyDataError,
    ConfigError,
)


class TestNursingHandoffError:
    """测试 NursingHandoffError 基类"""

    def test_basic_error_with_message(self):
        """测试基本的错误消息"""
        err = NursingHandoffError("测试错误消息")
        assert "测试错误消息" in str(err)
        assert err.message == "测试错误消息"
        assert err.hint is None

    def test_error_with_hint(self):
        """测试带提示的错误"""
        err = NursingHandoffError("错误消息", hint="请检查输入")
        assert "错误消息" in str(err)
        assert "请检查输入" in str(err)
        assert err.message == "错误消息"
        assert err.hint == "请检查输入"

    def test_error_inheritance(self):
        """测试错误继承"""
        err = FileNotFoundFriendlyError("test.txt")
        assert isinstance(err, NursingHandoffError)
        assert isinstance(err, Exception)


class TestFileNotFoundFriendlyError:
    """测试 FileNotFoundFriendlyError"""

    def test_basic_error(self):
        """测试基本错误"""
        err = FileNotFoundFriendlyError("/path/to/file.txt")
        assert "/path/to/file.txt" in err.message
        assert "test" not in err.message.lower() or "不存在" in err.message

    def test_error_with_supported_formats(self):
        """测试带支持格式的错误"""
        err = FileNotFoundFriendlyError(
            "file.txt",
            supported_formats=".xlsx, .csv"
        )
        assert "file.txt" in err.message
        assert ".xlsx, .csv" in err.message

    def test_error_with_custom_hint(self):
        """测试带自定义提示的错误"""
        err = FileNotFoundFriendlyError(
            "file.csv",
            hint="使用绝对路径试试"
        )
        assert err.hint == "使用绝对路径试试"


class TestDataFormatError:
    """测试 DataFormatError"""

    def test_basic_error(self):
        """测试基本错误"""
        err = DataFormatError("Excel 文件格式损坏")
        assert "Excel 文件格式损坏" in err.message

    def test_error_with_hint(self):
        """测试带提示的错误"""
        err = DataFormatError(
            "CSV 解析失败",
            hint="检查 CSV 是否为有效格式"
        )
        assert err.hint == "检查 CSV 是否为有效格式"
        assert "检查 CSV" in str(err)

    def test_default_hint(self):
        """测试默认提示"""
        err = DataFormatError("格式错误")
        assert err.hint is not None
        assert "Excel" in err.hint or "文件" in err.hint


class TestEmptyDataError:
    """测试 EmptyDataError"""

    def test_basic_error(self):
        """测试基本错误"""
        err = EmptyDataError("/path/to/empty.csv")
        assert "/path/to/empty.csv" in err.message
        assert "空" in err.message or "没有数据" in err.message

    def test_error_with_hint(self):
        """测试带自定义提示的错误"""
        err = EmptyDataError(
            "empty.xlsx",
            hint="添加表头和数据行"
        )
        assert err.hint == "添加表头和数据行"

    def test_default_hint(self):
        """测试默认提示"""
        err = EmptyDataError("empty.csv")
        assert err.hint is not None
        assert "表头" in err.hint or "数据" in err.hint


class TestConfigError:
    """测试 ConfigError"""

    def test_basic_error(self):
        """测试基本错误"""
        err = ConfigError("配置文件缺少必填字段")
        assert "配置文件缺少必填字段" in err.message

    def test_error_with_hint(self):
        """测试带提示的错误"""
        err = ConfigError(
            "YAML 语法错误",
            hint="检查缩进是否正确"
        )
        assert err.hint == "检查缩进是否正确"

    def test_default_hint(self):
        """测试默认提示"""
        err = ConfigError("配置错误")
        assert err.hint is not None
        assert "YAML" in err.hint or "格式" in err.hint
