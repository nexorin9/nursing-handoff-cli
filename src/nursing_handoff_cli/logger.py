"""日志系统模块

支持 DEBUG/INFO/WARNING/ERROR 四级日志，日志文件写入 logs/nursing_handoff_{date}.log，
CLI 输出使用 Rich 美化。
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Literal

from rich.console import Console
from rich.logging import RichHandler
from rich.traceback import install as install_rich_traceback


class RichTracebackFormatter(logging.Formatter):
    """带颜色的 traceback 格式化器"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.console = Console()

    def format(self, record):
        if record.exc_info:
            # 使用 Rich 的 traceback 格式化
            import traceback
            exc_text = "".join(traceback.format_exception(*record.exc_info))
            record.exc_text = f"[red]{exc_text}[/red]"
        return super().format(record)


def setup_logger(
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO",
    log_file: Optional[str] = None,
    project_root: Optional[Path] = None,
) -> logging.Logger:
    """配置日志系统

    Args:
        log_level: 日志级别（DEBUG/INFO/WARNING/ERROR）
        log_file: 日志文件路径。如果为 None，则自动创建在项目子目录 logs/ 下，
                  文件名为 nursing_handoff_{日期}.log
        project_root: 项目根目录，用于确定日志目录。默认为 None 时使用当前工作目录。

    Returns:
        配置好的 logger 实例
    """
    # 确定日志目录
    if project_root is None:
        project_root = Path.cwd()

    log_dir = project_root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    # 确定日志文件路径
    if log_file is None:
        date_str = datetime.now().strftime("%Y-%m-%d")
        log_file = log_dir / f"nursing_handoff_{date_str}.log"
    else:
        log_file = Path(log_file)
        log_file.parent.mkdir(parents=True, exist_ok=True)

    # 创建 logger
    logger = logging.getLogger("nursing_handoff")

    # 避免重复添加 handler
    if logger.handlers:
        logger.handlers.clear()

    # 设置日志级别
    level_map = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "ERROR": logging.ERROR,
    }
    logger.setLevel(level_map.get(log_level, logging.INFO))

    # 文件 handler - 详细格式，保留时间戳和堆栈
    file_handler = logging.FileHandler(
        log_file,
        encoding="utf-8",
        mode="a",
    )
    file_handler.setLevel(logging.DEBUG)  # 文件记录所有级别

    # 文件日志格式 - 详细时间戳
    file_formatter = logging.Formatter(
        fmt="%(asctime)s.%(msecs)03d [%(levelname)s] %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(file_formatter)

    # CLI handler - 使用 Rich 美化输出
    console = Console()

    # 安装 Rich traceback
    install_rich_traceback(console=console, show_locals=False, suppress=[])

    rich_handler = RichHandler(
        console=console,
        rich_tracebacks=True,
        show_time=True,
        show_path=False,
        markup=True,
    )
    rich_handler.setLevel(level_map.get(log_level, logging.INFO))

    # CLI 日志格式
    console_formatter = logging.Formatter(
        fmt="%(message)s",
    )
    rich_handler.setFormatter(console_formatter)

    # 添加 handlers
    logger.addHandler(file_handler)
    logger.addHandler(rich_handler)

    # 禁止向 root logger 传播
    logger.propagate = False

    return logger


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """获取 logger 实例的便捷函数

    Args:
        name: logger 名称。如果为 None，返回主 logger（nursing_handoff）

    Returns:
        logger 实例
    """
    if name:
        return logging.getLogger(f"nursing_handoff.{name}")
    return logging.getLogger("nursing_handoff")


class LoggerAdapter(logging.LoggerAdapter):
    """带上下文的日志适配器"""

    def process(self, msg, kwargs):
        # 添加上下文信息
        if self.extra:
            context_str = " ".join(f"[{k}={v}]" for k, v in self.extra.items())
            msg = f"{context_str} {msg}"
        return msg, kwargs


def get_context_logger(context: dict) -> LoggerAdapter:
    """获取带上下文的 logger

    Args:
        context: 上下文信息字典，如 {"user": "张三", "action": "生成摘要"}

    Returns:
        LoggerAdapter 实例
    """
    logger = get_logger()
    return LoggerAdapter(logger, context)