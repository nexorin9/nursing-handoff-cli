"""配置文件加载模块 - 加载 YAML 格式的护理记录字段映射配置"""

import yaml
from pathlib import Path
from typing import Any, Dict, Optional

# 默认配置文件路径
DEFAULT_CONFIG_PATH = Path(__file__).parent.parent.parent / "config" / "default_config.yaml"


class ConfigError(Exception):
    """配置相关错误的基类"""

    pass


class ConfigFileNotFoundError(ConfigError):
    """配置文件不存在"""

    pass


class ConfigSyntaxError(ConfigError):
    """配置文件语法错误"""

    pass


class TemplateNotFoundError(ConfigError):
    """指定的模板不存在"""

    pass


def load_config(yaml_path: Optional[str] = None) -> Dict[str, Any]:
    """
    加载 YAML 配置文件

    Args:
        yaml_path: 配置文件路径，如果为 None 则使用默认配置

    Returns:
        配置字典

    Raises:
        ConfigFileNotFoundError: 配置文件不存在
        ConfigSyntaxError: YAML 语法错误
    """
    if yaml_path is None:
        config_path = DEFAULT_CONFIG_PATH
    else:
        config_path = Path(yaml_path)

    # 检查文件是否存在
    if not config_path.exists():
        raise ConfigFileNotFoundError(
            f"配置文件不存在: {config_path}\n"
            f"提示: 请确保配置文件路径正确，或使用默认配置（不指定 --config 参数）"
        )

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ConfigSyntaxError(
            f"配置文件语法错误: {config_path}\n"
            f"错误详情: {e}\n"
            f"提示: 请检查 YAML 格式是否正确（如缩进、引号、冒号等）"
        )

    if config is None:
        config = {}

    return config


def get_template_config(
    config: Dict[str, Any], template_name: str = "standard"
) -> Dict[str, Any]:
    """
    根据模板名称获取对应的配置

    Args:
        config: 完整配置字典
        template_name: 模板名称（如 standard、emergency、icu）

    Returns:
        指定模板的配置字典

    Raises:
        TemplateNotFoundError: 指定的模板不存在
    """
    templates = config.get("templates", {})

    if template_name not in templates:
        available = ", ".join(templates.keys()) if templates else "无"
        raise TemplateNotFoundError(
            f"模板 '{template_name}' 不存在\n"
            f"可用模板: {available}\n"
            f"提示: 请检查模板名称是否正确"
        )

    return templates[template_name]


def validate_config(config: Dict[str, Any]) -> bool:
    """
    验证配置结构是否完整

    Args:
        config: 配置字典

    Returns:
        配置是否有效
    """
    # 检查必要的顶级键
    required_keys = ["templates"]
    for key in required_keys:
        if key not in config:
            return False

    # 检查每个模板是否有字段映射
    templates = config.get("templates", {})
    for name, template in templates.items():
        if "field_mappings" not in template:
            return False

    return True


def list_available_templates(config: Dict[str, Any]) -> list:
    """
    列出所有可用的模板名称

    Args:
        config: 配置字典

    Returns:
        模板名称列表
    """
    return list(config.get("templates", {}).keys())


class DepartmentNotFoundError(ConfigError):
    """指定的科室不存在"""

    pass


def get_department_config(
    config: Dict[str, Any], department: str
) -> Dict[str, Any]:
    """
    根据科室名称获取科室配置

    Args:
        config: 完整配置字典
        department: 科室名称

    Returns:
        科室配置字典

    Raises:
        DepartmentNotFoundError: 指定的科室不存在
    """
    departments = config.get("departments", {})

    if department not in departments:
        available = ", ".join(departments.keys()) if departments else "无"
        raise DepartmentNotFoundError(
            f"科室 '{department}' 不存在\n"
            f"可用科室: {available}\n"
            f"提示: 请检查科室名称是否正确，或使用 --department 参数指定"
        )

    return departments[department]


def get_template_for_department(
    config: Dict[str, Any], department: str
) -> str:
    """
    根据科室名称获取对应的模板名称

    Args:
        config: 完整配置字典
        department: 科室名称

    Returns:
        模板名称字符串

    Raises:
        DepartmentNotFoundError: 指定的科室不存在
    """
    dept_config = get_department_config(config, department)
    return dept_config.get("template", "standard")


def list_departments(config: Dict[str, Any]) -> list:
    """
    列出所有已配置的科室名称

    Args:
        config: 配置字典

    Returns:
        科室名称列表
    """
    return list(config.get("departments", {}).keys())


def get_default_department(config: Dict[str, Any]) -> str:
    """
    获取默认科室名称

    Args:
        config: 配置字典

    Returns:
        默认科室名称字符串
    """
    return config.get("default_department", "内科")
