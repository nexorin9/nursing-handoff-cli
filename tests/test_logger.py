"""日志系统单元测试"""

import logging
import tempfile
from pathlib import Path
from datetime import date

import pytest

from nursing_handoff_cli.logger import (
    setup_logger,
    get_logger,
    get_context_logger,
    LoggerAdapter,
)


class TestSetupLogger:
    """测试 setup_logger 函数"""

    def test_setup_logger_creates_log_dir(self, tmp_path):
        """测试 setup_logger 是否创建日志目录"""
        logger = setup_logger(project_root=tmp_path)

        log_dir = tmp_path / "logs"
        assert log_dir.exists()
        assert log_dir.is_dir()

        # 清理
        logger.handlers.clear()

    def test_setup_logger_creates_log_file(self, tmp_path):
        """测试 setup_logger 是否创建日志文件"""
        logger = setup_logger(project_root=tmp_path)

        log_dir = tmp_path / "logs"
        today = date.today().strftime("%Y-%m-%d")
        expected_log_file = log_dir / f"nursing_handoff_{today}.log"

        assert expected_log_file.exists()

        # 清理
        logger.handlers.clear()

    def test_setup_logger_custom_log_file(self, tmp_path):
        """测试自定义日志文件路径"""
        custom_log = tmp_path / "custom" / "test.log"
        logger = setup_logger(log_file=str(custom_log), project_root=tmp_path)

        assert custom_log.exists()

        # 清理
        logger.handlers.clear()

    def test_setup_logger_returns_logger(self, tmp_path):
        """测试 setup_logger 返回 logger 实例"""
        logger = setup_logger(project_root=tmp_path)

        assert isinstance(logger, logging.Logger)
        assert logger.name == "nursing_handoff"

        # 清理
        logger.handlers.clear()

    def test_setup_logger_sets_correct_level(self, tmp_path):
        """测试日志级别设置"""
        # 测试 INFO 级别
        logger = setup_logger(log_level="INFO", project_root=tmp_path)
        assert logger.level == logging.INFO

        # 测试 DEBUG 级别
        logger = setup_logger(log_level="DEBUG", project_root=tmp_path)
        assert logger.level == logging.DEBUG

        # 测试 WARNING 级别
        logger = setup_logger(log_level="WARNING", project_root=tmp_path)
        assert logger.level == logging.WARNING

        # 测试 ERROR 级别
        logger = setup_logger(log_level="ERROR", project_root=tmp_path)
        assert logger.level == logging.ERROR

        # 清理
        logger.handlers.clear()

    def test_setup_logger_has_two_handlers(self, tmp_path):
        """测试 setup_logger 添加了两个 handler（文件和 CLI）"""
        logger = setup_logger(project_root=tmp_path)

        assert len(logger.handlers) == 2

        # 清理
        logger.handlers.clear()

    def test_setup_logger_no_duplicate_handlers(self, tmp_path):
        """测试 setup_logger 不会重复添加 handler"""
        logger = setup_logger(project_root=tmp_path)
        initial_handler_count = len(logger.handlers)

        # 再次调用
        setup_logger(project_root=tmp_path)

        # handler 数量应该不变（因为会 clear）
        assert len(logger.handlers) == initial_handler_count

        # 清理
        logger.handlers.clear()

    def test_setup_logger_file_handler_debug_level(self, tmp_path):
        """测试文件 handler 设置为 DEBUG 级别"""
        logger = setup_logger(log_level="INFO", project_root=tmp_path)

        file_handler = None
        for handler in logger.handlers:
            if isinstance(handler, logging.FileHandler):
                file_handler = handler
                break

        assert file_handler is not None
        assert file_handler.level == logging.DEBUG

        # 清理
        logger.handlers.clear()

    def test_setup_logger_rich_handler_info_level(self, tmp_path):
        """测试 Rich handler 使用指定的日志级别"""
        logger = setup_logger(log_level="WARNING", project_root=tmp_path)

        from rich.logging import RichHandler
        rich_handler = None
        for handler in logger.handlers:
            if isinstance(handler, RichHandler):
                rich_handler = handler
                break

        assert rich_handler is not None
        assert rich_handler.level == logging.WARNING

        # 清理
        logger.handlers.clear()

    def test_setup_logger_propagate_false(self, tmp_path):
        """测试 logger.propagate 设置为 False"""
        logger = setup_logger(project_root=tmp_path)

        assert logger.propagate is False

        # 清理
        logger.handlers.clear()


class TestGetLogger:
    """测试 get_logger 函数"""

    def test_get_logger_returns_main_logger(self):
        """测试 get_logger() 返回主 logger"""
        logger = get_logger()

        assert isinstance(logger, logging.Logger)
        assert logger.name == "nursing_handoff"

    def test_get_logger_with_name(self):
        """测试 get_logger('xxx') 返回子 logger"""
        logger = get_logger("test")

        assert isinstance(logger, logging.Logger)
        assert logger.name == "nursing_handoff.test"

    def test_get_logger_returns_same_instance(self):
        """测试 get_logger 返回相同实例"""
        logger1 = get_logger()
        logger2 = get_logger()

        assert logger1 is logger2


class TestGetContextLogger:
    """测试 get_context_logger 函数"""

    def test_get_context_logger_returns_adapter(self):
        """测试 get_context_logger 返回 LoggerAdapter"""
        context = {"user": "test_user", "action": "test_action"}
        adapter = get_context_logger(context)

        assert isinstance(adapter, LoggerAdapter)

    def test_get_context_logger_includes_context_in_message(self):
        """测试带上下文的 logger 在消息中包含上下文"""
        # 创建一个临时的日志文件
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            logger = setup_logger(project_root=tmp_path)

            context = {"action": "test"}
            adapter = get_context_logger(context)

            # LoggerAdapter 的 process 方法测试
            msg, kwargs = adapter.process("test message", {})
            assert "action=test" in msg

            # 清理
            logger.handlers.clear()


class TestLoggerIntegration:
    """日志系统集成测试"""

    def test_logger_write_to_file(self, tmp_path):
        """测试日志写入文件"""
        logger = setup_logger(log_level="DEBUG", project_root=tmp_path)

        test_message = "Test log message for file writing"
        logger.info(test_message)

        # 检查文件内容
        log_dir = tmp_path / "logs"
        today = date.today().strftime("%Y-%m-%d")
        log_file = log_dir / f"nursing_handoff_{today}.log"

        with open(log_file, "r", encoding="utf-8") as f:
            content = f.read()

        assert test_message in content

        # 清理
        logger.handlers.clear()

    def test_logger_all_levels(self, tmp_path):
        """测试所有日志级别"""
        logger = setup_logger(log_level="DEBUG", project_root=tmp_path)

        # 这些调用不应该抛出异常
        logger.debug("Debug message")
        logger.info("Info message")
        logger.warning("Warning message")
        logger.error("Error message")

        # 清理
        logger.handlers.clear()

    def test_multiple_loggers_same_file(self, tmp_path):
        """测试多个 logger 写入同一文件"""
        # 配置主 logger
        main_logger = setup_logger(project_root=tmp_path)

        # 获取子 logger
        sub_logger = get_logger("sub")

        main_logger.info("Main logger message")
        sub_logger.info("Sub logger message")

        # 检查文件内容
        log_dir = tmp_path / "logs"
        today = date.today().strftime("%Y-%m-%d")
        log_file = log_dir / f"nursing_handoff_{today}.log"

        with open(log_file, "r", encoding="utf-8") as f:
            content = f.read()

        assert "Main logger message" in content
        assert "Sub logger message" in content

        # 清理
        main_logger.handlers.clear()
        sub_logger.handlers.clear()
