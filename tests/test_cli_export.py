"""CLI export 命令的单元测试"""

import pytest
import tempfile
import os
import json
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


class TestExportCommand:
    """export 命令的单元测试"""

    def test_export_help(self):
        """测试 export --help 显示帮助信息"""
        result = runner.invoke(app, ["export", "--help"])
        assert result.exit_code == 0
        assert "导出护理交班摘要" in result.stdout
        assert "--date" in result.stdout or "-d" in result.stdout
        assert "--shift" in result.stdout or "-s" in result.stdout
        assert "--format" in result.stdout or "-f" in result.stdout

    def test_export_txt_format(self):
        """测试导出为 txt 格式"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--format", "txt",
                "--output-dir", tmpdir,
            ])
            assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
            # 验证文件已创建
            files = os.listdir(tmpdir)
            txt_files = [f for f in files if f.endswith(".txt")]
            assert len(txt_files) > 0

    def test_export_html_format(self):
        """测试导出为 html 格式"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--format", "html",
                "--output-dir", tmpdir,
            ])
            assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
            # 验证文件已创建
            files = os.listdir(tmpdir)
            html_files = [f for f in files if f.endswith(".html")]
            assert len(html_files) > 0

    def test_export_json_format(self):
        """测试导出为 json 格式"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--format", "json",
                "--output-dir", tmpdir,
            ])
            assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
            # 验证文件已创建
            files = os.listdir(tmpdir)
            json_files = [f for f in files if f.endswith(".json")]
            assert len(json_files) > 0
            # 验证 JSON 格式正确
            json_path = os.path.join(tmpdir, json_files[0])
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            # JSON 结构为 {version, generated_at, shift_info: {date, ...}, patients: [...]}
            assert "shift_info" in data
            assert "patients" in data
            assert "date" in data["shift_info"]

    def test_export_multiple_formats(self):
        """测试同时导出多种格式"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--format", "txt,html,json",
                "--output-dir", tmpdir,
            ])
            assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
            files = os.listdir(tmpdir)
            assert len(files) >= 3  # txt, html, json

    def test_export_multiple_shifts(self):
        """测试同时导出多个班次"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning,afternoon,night",
                "--format", "txt",
                "--output-dir", tmpdir,
            ])
            assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
            files = os.listdir(tmpdir)
            assert len(files) >= 3  # 3 个班次

    def test_export_with_template(self):
        """测试使用模板导出"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            for template in ["plain", "print", "md"]:
                result = runner.invoke(app, [
                    "export",
                    str(csv_path),
                    "--date", "2026-04-08",
                    "--shift", "morning",
                    "--template", template,
                    "--format", "txt",
                    "--output-dir", tmpdir,
                ])
                assert result.exit_code == 0, f"Template {template} failed: {result.stdout}"

    def test_export_with_output_dir_created(self):
        """测试输出目录自动创建"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = os.path.join(tmpdir, "subdir", "nested")
            result = runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--format", "txt",
                "--output-dir", output_dir,
            ])
            assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
            assert os.path.exists(output_dir)

    def test_export_file_not_found(self):
        """测试文件不存在"""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, [
                "export",
                "nonexistent_file.csv",
                "--date", "2026-04-08",
                "--shift", "morning",
                "--format", "txt",
                "--output-dir", tmpdir,
            ])
            assert result.exit_code == 1
            assert "不存在" in result.stdout or "not exist" in result.stdout.lower()

    def test_export_invalid_shift(self):
        """测试无效的班次类型"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "invalid",
                "--format", "txt",
                "--output-dir", tmpdir,
            ])
            assert result.exit_code == 1
            assert "无效的班次类型" in result.stdout

    def test_export_invalid_format(self):
        """测试无效的导出格式"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--format", "pdf",  # 不支持的格式
                "--output-dir", tmpdir,
            ])
            assert result.exit_code == 1
            assert "无效的格式" in result.stdout

    def test_export_with_department(self):
        """测试指定科室"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--format", "txt",
                "--output-dir", tmpdir,
                "--department", "ICU",
            ])
            assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"

    def test_export_with_shift_start_end(self):
        """测试自定义班次时间"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--shift-start", "08:00",
                "--shift-end", "16:00",
                "--format", "txt",
                "--output-dir", tmpdir,
            ])
            assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"

    def test_export_default_date(self):
        """测试默认日期"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, [
                "export",
                str(csv_path),
                "--shift", "morning",
                "--format", "txt",
                "--output-dir", tmpdir,
            ])
            # 不应报错，日期默认为今天
            assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"

    def test_export_default_output_dir(self):
        """测试默认输出目录为当前目录"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        result = runner.invoke(app, [
            "export",
            str(csv_path),
            "--date", "2026-04-08",
            "--shift", "morning",
            "--format", "txt",
        ])
        # 默认输出到当前目录
        assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"


class TestExportCommandOutput:
    """export 命令输出内容的测试"""

    def test_txt_output_contains_content(self):
        """测试 txt 导出包含内容"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--format", "txt",
                "--output-dir", tmpdir,
            ])
            files = [f for f in os.listdir(tmpdir) if f.endswith(".txt")]
            if files:
                with open(os.path.join(tmpdir, files[0]), "r", encoding="utf-8") as f:
                    content = f.read()
                assert len(content) > 0

    def test_html_output_has_html_structure(self):
        """测试 html 导出包含 HTML 结构"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--format", "html",
                "--output-dir", tmpdir,
            ])
            files = [f for f in os.listdir(tmpdir) if f.endswith(".html")]
            if files:
                with open(os.path.join(tmpdir, files[0]), "r", encoding="utf-8") as f:
                    content = f.read()
                assert "<html" in content.lower() or "<!DOCTYPE" in content

    def test_json_output_is_valid_json(self):
        """测试 json 导出是合法的 JSON"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--format", "json",
                "--output-dir", tmpdir,
            ])
            files = [f for f in os.listdir(tmpdir) if f.endswith(".json")]
            if files:
                json_path = os.path.join(tmpdir, files[0])
                with open(json_path, "r", encoding="utf-8") as f:
                    data = json.load(f)  # 如果不是合法 JSON 这里会抛异常
                assert data is not None

    def test_json_output_has_expected_structure(self):
        """测试 json 导出包含预期字段"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        with tempfile.TemporaryDirectory() as tmpdir:
            runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--format", "json",
                "--output-dir", tmpdir,
            ])
            files = [f for f in os.listdir(tmpdir) if f.endswith(".json")]
            if files:
                json_path = os.path.join(tmpdir, files[0])
                with open(json_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                # JSON 结构：{shift_info: {date, shift_type, ...}, patients: [...], ...}
                assert "shift_info" in data
                assert "patients" in data
                assert "date" in data["shift_info"]


class TestExportCommandEdgeCases:
    """export 命令边界情况测试"""

    def test_export_with_custom_config(self):
        """测试使用自定义配置文件"""
        csv_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.csv"
        config_path = PROJECT_ROOT / "nursing-handoff-cli" / "config" / "default_config.yaml"
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, [
                "export",
                str(csv_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--format", "txt",
                "--output-dir", tmpdir,
                "--config", str(config_path),
            ])
            assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"

    def test_export_empty_data(self):
        """测试空数据文件"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("床号,患者姓名,性别\n")  # 只有表头，没有数据
            empty_csv = f.name

        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                result = runner.invoke(app, [
                    "export",
                    empty_csv,
                    "--date", "2026-04-08",
                    "--shift", "morning",
                    "--format", "txt",
                    "--output-dir", tmpdir,
                ])
                # 应该报错或优雅处理
                assert result.exit_code != 0 or "空" in result.stdout or "empty" in result.stdout.lower()
        finally:
            if os.path.exists(empty_csv):
                os.unlink(empty_csv)

    def test_export_excel_file(self):
        """测试导出 Excel 文件"""
        xlsx_path = PROJECT_ROOT / "nursing-handoff-cli" / "data" / "sample" / "sample_nursing_record.xlsx"
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, [
                "export",
                str(xlsx_path),
                "--date", "2026-04-08",
                "--shift", "morning",
                "--format", "txt",
                "--output-dir", tmpdir,
            ])
            assert result.exit_code == 0, f"stdout: {result.stdout}, stderr: {result.stderr}"
            files = [f for f in os.listdir(tmpdir) if f.endswith(".txt")]
            assert len(files) > 0
