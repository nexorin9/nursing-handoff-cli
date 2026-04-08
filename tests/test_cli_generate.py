"""CLI generate 命令的单元测试"""

import pytest
import tempfile
import os
from pathlib import Path
from typer.testing import CliRunner

# 导入 CLI app
from nursing_handoff_cli.main import app

runner = CliRunner()

# 获取项目根目录（round root）
PROJECT_ROOT = Path(__file__).parent.parent.parent


@pytest.fixture(autouse=True)
def change_to_project_root():
    """每个测试前切换到项目根目录"""
    original_cwd = os.getcwd()
    os.chdir(str(PROJECT_ROOT))
    yield
    os.chdir(original_cwd)


class TestGenerateCommand:
    """generate 命令的单元测试"""

    def test_generate_help(self):
        """测试 generate --help 显示帮助信息"""
        result = runner.invoke(app, ["generate", "--help"])
        assert result.exit_code == 0
        assert "生成护理交班摘要" in result.stdout
        assert "--date" in result.stdout or "-d" in result.stdout
        assert "--shift" in result.stdout or "-s" in result.stdout
        assert "--template" in result.stdout or "-t" in result.stdout

    def test_generate_with_csv(self):
        """测试使用 CSV 文件生成摘要"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        result = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--template", "plain",
        ])
        assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
        assert "张三" in result.stdout or "李四" in result.stdout

    def test_generate_with_excel(self):
        """测试使用 Excel 文件生成摘要"""
        xlsx_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.xlsx"
        result = runner.invoke(app, [
            "generate",
            str(xlsx_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--template", "plain",
        ])
        assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
        assert "张三" in result.stdout or "李四" in result.stdout

    def test_generate_with_md_template(self):
        """测试使用 Markdown 模板生成摘要"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        result = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--template", "md",
        ])
        assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
        assert "护理交接班记录" in result.stdout

    def test_generate_with_print_template(self):
        """测试使用打印格式化模板生成摘要"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        result = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--template", "print",
        ])
        assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"

    def test_generate_with_output_file(self):
        """测试输出到文件"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            output_path = f.name

        try:
            result = runner.invoke(app, [
                "generate",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--template", "plain",
                "--output", output_path,
            ])
            assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
            # 验证文件已创建且包含内容
            with open(output_path, "r", encoding="utf-8") as f:
                content = f.read()
            assert "张三" in content or "李四" in content
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)

    def test_generate_with_department(self):
        """测试指定科室参数"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        result = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--department", "内科",
        ])
        assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"

    def test_generate_with_shift_start_end(self):
        """测试自定义班次时间"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        result = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--shift-start", "08:00",
            "--shift-end", "16:00",
        ])
        assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"

    def test_generate_invalid_shift_type(self):
        """测试无效的班次类型"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        result = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "invalid_shift",
        ])
        assert result.exit_code == 1
        assert "无效的班次类型" in result.stdout

    def test_generate_invalid_template_type(self):
        """测试无效的模板类型"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        result = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--template", "invalid_template",
        ])
        assert result.exit_code == 1
        assert "无效的模板类型" in result.stdout

    def test_generate_file_not_found(self):
        """测试文件不存在"""
        result = runner.invoke(app, [
            "generate",
            "nonexistent_file.csv",
            "--date", "2026-04-08",
            "--shift", "morning",
        ])
        assert result.exit_code == 1
        assert "不存在" in result.stdout or "not exist" in result.stdout.lower()

    def test_generate_default_date(self):
        """测试默认日期为今天"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        result = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--shift", "morning",
        ])
        # 不应报错，日期应默认为今天
        assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"

    def test_generate_all_shift_types(self):
        """测试所有班次类型"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        for shift in ["morning", "afternoon", "night"]:
            result = runner.invoke(app, [
                "generate",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", shift,
            ])
            assert result.exit_code == 0, f"Shift {shift} failed: {result.stdout}"


class TestGenerateCommandOutput:
    """generate 命令输出格式的测试"""

    def test_output_contains_patient_info(self):
        """测试输出包含患者信息"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        result = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--template", "plain",
        ])
        assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
        # 验证输出包含基本患者信息
        assert "床" in result.stdout or "床号" in result.stdout

    def test_output_contains_shift_info(self):
        """测试输出包含交班信息"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        result = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--template", "plain",
        ])
        assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
        # 验证输出包含日期和班次信息
        assert "2026-04-08" in result.stdout
        assert "上午班" in result.stdout or "morning" in result.stdout

    def test_md_template_contains_markdown_elements(self):
        """测试 Markdown 模板输出包含 Markdown 元素"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        result = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--template", "md",
        ])
        assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
        # Markdown 应该包含标题或表格等元素
        assert "#" in result.stdout or "|" in result.stdout

    def test_print_template_width_limit(self):
        """测试打印模板行宽限制"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        result = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--template", "print",
        ])
        assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
        # 验证每行不超过80字符（通过检查不含超长行）
        lines = result.stdout.split("\n")
        for line in lines:
            if line.strip() and "=" not in line[:5]:  # 跳过标题分隔线
                assert len(line) <= 80, f"Line exceeds 80 chars: {len(line)}"


class TestGenerateCommandEdgeCases:
    """generate 命令边界情况测试"""

    def test_generate_with_config_option(self):
        """测试使用自定义配置文件"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        config_path = PROJECT_ROOT / "nursing-handoff-cli" / "config" / "default_config.yaml"
        result = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--config", str(config_path),
        ])
        # 配置加载应该成功或优雅降级
        assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"

    def test_generate_multiple_times_consistent(self):
        """测试多次生成结果一致性"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        result1 = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--template", "plain",
        ])
        result2 = runner.invoke(app, [
            "generate",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--template", "plain",
        ])
        # 相同输入应产生相同输出
        assert result1.stdout == result2.stdout
