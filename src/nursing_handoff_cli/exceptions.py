"""统一异常类模块 - 定义护理交接班工具的异常体系

所有模块的异常都继承自 NursingHandoffError 基类，
提供统一的中文友好错误提示。
"""

from typing import Optional


# =============================================================================
# 基础异常类
# =============================================================================

class NursingHandoffError(Exception):
    """
    护理交接班工具的异常基类

    所有自定义异常都应继承此类。
    提供统一的中文友好错误提示格式。
    """

    def __init__(self, message: str, hint: Optional[str] = None):
        """
        初始化异常

        Args:
            message: 错误信息
            hint: 解决问题的提示（可选）
        """
        self.message = message
        self.hint = hint
        full_message = message
        if hint:
            full_message += f"\n提示: {hint}"
        super().__init__(full_message)


# =============================================================================
# 统一错误类型（用户友好提示）
# =============================================================================

class FileNotFoundFriendlyError(NursingHandoffError):
    """
    文件不存在的友好错误

    当用户指定的文件不存在时触发，提供清晰的提示信息。
    """

    def __init__(
        self,
        file_path: str,
        supported_formats: Optional[str] = None,
        hint: Optional[str] = None
    ):
        """
        Args:
            file_path: 不存在的文件路径
            supported_formats: 支持的文件格式提示
            hint: 额外的提示信息
        """
        msg = f"文件不存在: {file_path}"
        if supported_formats:
            msg += f"\n支持的文件格式: {supported_formats}"

        default_hint = "请检查文件路径是否正确，或使用绝对路径"
        final_hint = hint or default_hint
        super().__init__(msg, final_hint)


class DataFormatError(NursingHandoffError):
    """
    数据格式错误

    当读取的文件格式不符合预期时触发。
    """

    def __init__(self, message: str, hint: Optional[str] = None):
        """
        Args:
            message: 格式错误的具体描述
            hint: 解决问题的提示
        """
        default_hint = "请确保文件格式正确，Excel 文件未损坏"
        super().__init__(message, hint or default_hint)


class EmptyDataError(NursingHandoffError):
    """
    空数据错误

    当读取的文件不包含任何数据时触发。
    """

    def __init__(self, file_path: str, hint: Optional[str] = None):
        """
        Args:
            file_path: 空数据文件的路径
            hint: 额外的提示信息
        """
        msg = f"文件中没有数据: {file_path}"
        default_hint = "请检查文件内容是否为空，或表头是否正确"
        super().__init__(msg, hint or default_hint)


class ConfigError(NursingHandoffError):
    """
    配置错误

    当配置文件不存在、格式错误或内容不完整时触发。
    """

    def __init__(self, message: str, hint: Optional[str] = None):
        """
        Args:
            message: 配置错误的具体描述
            hint: 解决问题的提示
        """
        default_hint = "请检查配置文件格式是否正确（YAML 语法）"
        super().__init__(message, hint or default_hint)


# =============================================================================
# 兼容旧接口的错误类型（供 data_loader 等模块使用）
# =============================================================================

class DataLoaderError(NursingHandoffError):
    """数据加载相关错误的基类（兼容旧接口）"""
    pass


class UnsupportedFileTypeError(DataLoaderError):
    """不支持的文件类型"""
    pass


class DataLoadError(DataLoaderError):
    """数据加载错误"""
    pass
