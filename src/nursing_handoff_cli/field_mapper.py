"""字段映射模块 - 将原始列名映射到标准字段名"""

from typing import Any, Dict, List, Optional, Set


class FieldMapperError(Exception):
    """字段映射相关错误的基类"""

    pass


class MappingNotLoadedError(FieldMapperError):
    """映射未加载"""

    pass


class UnmappedColumnError(FieldMapperError):
    """存在无法映射的列"""

    pass


class FieldMapper:
    """
    字段映射器

    将 Excel/CSV 中的原始列名（可能包含各种别名）映射到标准字段名
    """

    def __init__(self):
        self._mappings: Dict[str, List[str]] = {}  # 标准字段名 -> 别名列表
        self._reverse_map: Dict[str, str] = {}  # 别名（标准化后）-> 标准字段名
        self._standard_fields: Set[str] = set()
        self._template_name: Optional[str] = None

    def load_mapping(self, config: Dict[str, Any], template_name: str = "standard") -> "FieldMapper":
        """
        从配置加载字段映射

        Args:
            config: 配置字典（包含 templates 键）
            template_name: 模板名称（如 standard、emergency、icu）

        Returns:
            self（支持链式调用）

        Raises:
            FieldMapperError: 配置中找不到指定的模板或字段映射
        """
        templates = config.get("templates", {})

        if template_name not in templates:
            raise FieldMapperError(
                f"模板 '{template_name}' 不存在\n"
                f"可用模板: {', '.join(templates.keys())}"
            )

        template_config = templates[template_name]
        field_mappings = template_config.get("field_mappings", {})

        if not field_mappings:
            raise FieldMapperError(
                f"模板 '{template_name}' 中没有定义字段映射\n"
                f"提示: 请检查配置文件中的 field_mappings 部分"
            )

        self._mappings = {}
        self._reverse_map = {}
        self._standard_fields = set()
        self._template_name = template_name

        for standard_field, aliases in field_mappings.items():
            self._standard_fields.add(standard_field)
            self._mappings[standard_field] = []

            for alias in aliases:
                # 标准化别名：去除空白、转小写
                normalized_alias = self._normalize(alias)
                if normalized_alias:
                    self._mappings[standard_field].append(alias)
                    self._reverse_map[normalized_alias] = standard_field

        return self

    def _normalize(self, name: str) -> str:
        """
        标准化列名：去除空白字符，转小写

        Args:
            name: 原始列名

        Returns:
            标准化后的列名
        """
        return name.strip().lower()

    def map_row(self, raw_row: Dict[str, Any]) -> Dict[str, Any]:
        """
        将原始行（字典）映射到标准字段名

        Args:
            raw_row: 原始行数据，键为原始列名

        Returns:
            映射后的字典，键为标准字段名
        """
        if not self._reverse_map:
            raise MappingNotLoadedError(
                "字段映射未加载\n"
                "提示: 请先调用 load_mapping() 方法"
            )

        mapped_row: Dict[str, Any] = {}

        for raw_key, value in raw_row.items():
            normalized_key = self._normalize(raw_key)

            if normalized_key in self._reverse_map:
                standard_field = self._reverse_map[normalized_key]
                mapped_row[standard_field] = value
            else:
                # 对于无法映射的列，保留原键名作为未知字段
                mapped_row[raw_key] = value

        return mapped_row

    def map_rows(self, raw_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        批量映射行

        Args:
            raw_rows: 原始行列表

        Returns:
            映射后的行列表
        """
        return [self.map_row(row) for row in raw_rows]

    def get_standard_fields(self) -> List[str]:
        """
        获取所有标准字段名

        Returns:
            标准字段名列表
        """
        return sorted(list(self._standard_fields))

    def get_mapping_for_field(self, standard_field: str) -> List[str]:
        """
        获取某个标准字段的所有别名

        Args:
            standard_field: 标准字段名

        Returns:
            别名列表
        """
        return self._mappings.get(standard_field, [])

    def find_field_for_column(self, column_name: str) -> Optional[str]:
        """
        根据列名查找对应的标准字段名

        Args:
            column_name: 原始列名

        Returns:
            标准字段名，如果未找到则返回 None
        """
        normalized = self._normalize(column_name)
        return self._reverse_map.get(normalized)

    def get_unmapped_columns(self, raw_row: Dict[str, Any]) -> List[str]:
        """
        获取无法映射的列名

        Args:
            raw_row: 原始行数据

        Returns:
            无法映射的列名列表
        """
        unmapped = []
        for raw_key in raw_row.keys():
            normalized_key = self._normalize(raw_key)
            if normalized_key not in self._reverse_map:
                unmapped.append(raw_key)
        return unmapped

    def get_template_name(self) -> Optional[str]:
        """
        获取当前加载的模板名称

        Returns:
            模板名称
        """
        return self._template_name

    def has_mapping(self) -> bool:
        """
        检查是否已加载映射

        Returns:
            是否已加载映射
        """
        return bool(self._reverse_map)


def create_field_mapper(
    config: Dict[str, Any], template_name: str = "standard"
) -> FieldMapper:
    """
    创建并加载字段映射器的便捷函数

    Args:
        config: 配置字典
        template_name: 模板名称

    Returns:
        已加载映射的 FieldMapper 实例
    """
    mapper = FieldMapper()
    mapper.load_mapping(config, template_name)
    return mapper
