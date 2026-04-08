"""配置文件加载模块的单元测试"""

import pytest
from pathlib import Path
import tempfile
import os

from nursing_handoff_cli.config_loader import (
    load_config,
    get_template_config,
    validate_config,
    list_available_templates,
    ConfigFileNotFoundError,
    ConfigSyntaxError,
    TemplateNotFoundError,
)


class TestLoadConfig:
    """测试 load_config 函数"""

    def test_load_default_config(self):
        """测试加载默认配置文件"""
        config = load_config()
        assert config is not None
        assert "templates" in config
        assert "standard" in config["templates"]
        assert "emergency" in config["templates"]
        assert "icu" in config["templates"]

    def test_load_explicit_path(self):
        """测试显式指定配置文件路径"""
        config_path = Path(__file__).parent.parent / "config" / "default_config.yaml"
        config = load_config(str(config_path))
        assert config is not None
        assert "templates" in config

    def test_load_nonexistent_file(self):
        """测试加载不存在的配置文件"""
        with pytest.raises(ConfigFileNotFoundError) as exc_info:
            load_config("/nonexistent/path/config.yaml")
        assert "配置文件不存在" in str(exc_info.value)

    def test_load_invalid_yaml_syntax(self):
        """测试加载语法错误的 YAML 文件"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False, encoding="utf-8"
        ) as f:
            f.write("invalid: yaml: syntax:\n  - broken")
            temp_path = f.name

        try:
            with pytest.raises(ConfigSyntaxError) as exc_info:
                load_config(temp_path)
            assert "配置文件语法错误" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_load_empty_file(self):
        """测试加载空配置文件"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False, encoding="utf-8"
        ) as f:
            f.write("")
            temp_path = f.name

        try:
            config = load_config(temp_path)
            assert config == {}
        finally:
            os.unlink(temp_path)


class TestGetTemplateConfig:
    """测试 get_template_config 函数"""

    def test_get_standard_template(self):
        """测试获取标准模板配置"""
        config = load_config()
        template = get_template_config(config, "standard")
        assert template is not None
        assert "field_mappings" in template
        assert "patient_name" in template["field_mappings"]

    def test_get_emergency_template(self):
        """测试获取急诊模板配置"""
        config = load_config()
        template = get_template_config(config, "emergency")
        assert template is not None
        assert "field_mappings" in template
        assert "triage_level" in template["field_mappings"]

    def test_get_icu_template(self):
        """测试获取ICU模板配置"""
        config = load_config()
        template = get_template_config(config, "icu")
        assert template is not None
        assert "field_mappings" in template
        assert "gcs" in template["field_mappings"]

    def test_get_nonexistent_template(self):
        """测试获取不存在的模板"""
        config = load_config()
        with pytest.raises(TemplateNotFoundError) as exc_info:
            get_template_config(config, "nonexistent")
        assert "模板 'nonexistent' 不存在" in str(exc_info.value)
        assert "可用模板" in str(exc_info.value)

    def test_get_template_with_default(self):
        """测试获取默认模板"""
        config = load_config()
        template = get_template_config(config)
        # 默认应该是 standard
        assert template is not None


class TestValidateConfig:
    """测试 validate_config 函数"""

    def test_validate_valid_config(self):
        """测试验证有效配置"""
        config = load_config()
        assert validate_config(config) is True

    def test_validate_empty_config(self):
        """测试验证空配置"""
        assert validate_config({}) is False

    def test_validate_missing_templates(self):
        """测试验证缺少 templates 键的配置"""
        config = {"field_mappings": {}}
        assert validate_config(config) is False


class TestListAvailableTemplates:
    """测试 list_available_templates 函数"""

    def test_list_templates(self):
        """测试列出所有模板"""
        config = load_config()
        templates = list_available_templates(config)
        assert "standard" in templates
        assert "emergency" in templates
        assert "icu" in templates

    def test_list_templates_empty(self):
        """测试列出空模板列表"""
        config = {"templates": {}}
        templates = list_available_templates(config)
        assert templates == []


class TestConfigContent:
    """测试配置内容正确性"""

    def test_standard_template_has_required_fields(self):
        """测试标准模板包含所有必需字段"""
        config = load_config()
        template = get_template_config(config, "standard")
        field_mappings = template["field_mappings"]

        required_fields = [
            "patient_id",
            "patient_name",
            "bed_number",
            "diagnosis",
            "nursing_level",
            "temperature",
            "pulse",
            "blood_pressure",
        ]

        for field in required_fields:
            assert field in field_mappings, f"标准模板缺少字段: {field}"

    def test_icu_template_has_icu_specific_fields(self):
        """测试ICU模板包含ICU特有字段"""
        config = load_config()
        template = get_template_config(config, "icu")
        field_mappings = template["field_mappings"]

        icu_fields = ["gcs", "cvp", "ventilator", "dialysis"]

        for field in icu_fields:
            assert field in field_mappings, f"ICU模板缺少字段: {field}"

    def test_field_mappings_have_alternatives(self):
        """测试字段映射包含多个备选名称"""
        config = load_config()
        template = get_template_config(config, "standard")
        field_mappings = template["field_mappings"]

        # patient_name 应该有多个别名
        assert len(field_mappings["patient_name"]) >= 2

    def test_export_templates_defined(self):
        """测试导出模板配置存在"""
        config = load_config()
        assert "export" in config
        assert "templates" in config["export"]
        export_templates = config["export"]["templates"]
        template_names = [t["name"] for t in export_templates]
        assert "plain" in template_names
        assert "md" in template_names
