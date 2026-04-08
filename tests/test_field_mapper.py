"""字段映射模块的单元测试"""

import pytest
from nursing_handoff_cli.field_mapper import (
    FieldMapper,
    FieldMapperError,
    MappingNotLoadedError,
    create_field_mapper,
)


# 测试用的配置数据（简化版）
SAMPLE_CONFIG = {
    "templates": {
        "standard": {
            "name": "标准版",
            "field_mappings": {
                "patient_id": ["患者ID", "住院号", "patient_id"],
                "patient_name": ["患者姓名", "姓名", "name"],
                "bed_number": ["床号", "床位号", "bed"],
                "diagnosis": ["诊断", "diagnosis"],
                "nursing_level": ["护理级别", "nursing_level"],
                "temperature": ["体温", "temperature", "temp"],
                "pulse": ["脉搏", "pulse"],
                "blood_pressure": ["血压", "blood_pressure", "bp"],
            },
        },
        "emergency": {
            "name": "急诊版",
            "field_mappings": {
                "patient_id": ["患者ID", "急诊号"],
                "patient_name": ["患者姓名", "姓名"],
                "bed_number": ["床号", "座位号"],
                "triage_level": ["分诊级别", "triage_level"],
            },
        },
    }
}


class TestFieldMapperInit:
    """测试 FieldMapper 初始化"""

    def test_init_empty(self):
        """测试初始化为空"""
        mapper = FieldMapper()
        assert mapper.has_mapping() is False
        assert mapper.get_template_name() is None
        assert mapper.get_standard_fields() == []


class TestLoadMapping:
    """测试 load_mapping 方法"""

    def test_load_valid_template(self):
        """测试加载有效的模板"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        assert mapper.has_mapping() is True
        assert mapper.get_template_name() == "standard"
        assert "patient_id" in mapper.get_standard_fields()
        assert "patient_name" in mapper.get_standard_fields()

    def test_load_nonexistent_template(self):
        """测试加载不存在的模板"""
        mapper = FieldMapper()

        with pytest.raises(FieldMapperError) as exc_info:
            mapper.load_mapping(SAMPLE_CONFIG, "nonexistent")
        assert "不存在" in str(exc_info.value)

    def test_load_template_without_mappings(self):
        """测试加载没有字段映射的模板"""
        config = {"templates": {"empty": {"name": "空模板"}}}
        mapper = FieldMapper()

        with pytest.raises(FieldMapperError) as exc_info:
            mapper.load_mapping(config, "empty")
        assert "没有定义字段映射" in str(exc_info.value)

    def test_chaining(self):
        """测试链式调用"""
        mapper = FieldMapper()
        result = mapper.load_mapping(SAMPLE_CONFIG, "standard")
        assert result is mapper


class TestMapRow:
    """测试 map_row 方法"""

    def test_map_row_basic(self):
        """测试基本映射"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        raw_row = {
            "患者ID": "P001",
            "患者姓名": "张三",
            "床号": "101",
            "诊断": "肺炎",
        }

        mapped = mapper.map_row(raw_row)

        assert mapped["patient_id"] == "P001"
        assert mapped["patient_name"] == "张三"
        assert mapped["bed_number"] == "101"
        assert mapped["diagnosis"] == "肺炎"

    def test_map_row_with_english_keys(self):
        """测试使用英文键名映射"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        raw_row = {
            "patient_id": "P002",
            "name": "李四",
            "bed": "102",
            "diagnosis": "阑尾炎",
        }

        mapped = mapper.map_row(raw_row)

        assert mapped["patient_id"] == "P002"
        assert mapped["patient_name"] == "李四"
        assert mapped["bed_number"] == "102"
        assert mapped["diagnosis"] == "阑尾炎"

    def test_map_row_with_aliases(self):
        """测试使用别名映射"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        raw_row = {
            "住院号": "P003",
            "姓名": "王五",
            "床位号": "103",
        }

        mapped = mapper.map_row(raw_row)

        assert mapped["patient_id"] == "P003"
        assert mapped["patient_name"] == "王五"
        assert mapped["bed_number"] == "103"

    def test_map_row_whitespace_handling(self):
        """测试空白字符处理"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        raw_row = {
            "  患者ID  ": "P004",
            "患者姓名 ": "赵六",
            "床号": "104",
        }

        mapped = mapper.map_row(raw_row)

        assert mapped["patient_id"] == "P004"
        assert mapped["patient_name"] == "赵六"

    def test_map_row_case_insensitive(self):
        """测试大小写不敏感"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        # 注意：patient_name 的别名是 ["患者姓名", "姓名", "name"]
        # patient_id 的别名是 ["患者ID", "住院号", "patient_id"]
        # bed_number 的别名是 ["床号", "床位号", "bed"]
        # 所以使用小写别名
        raw_row = {
            "PATIENT_ID": "P005",
            "NAME": "孙七",
            "bed": "105",
        }

        mapped = mapper.map_row(raw_row)

        assert mapped["patient_id"] == "P005"
        assert mapped["patient_name"] == "孙七"
        assert mapped["bed_number"] == "105"

    def test_map_row_without_loading(self):
        """测试未加载映射时调用 map_row"""
        mapper = FieldMapper()

        with pytest.raises(MappingNotLoadedError) as exc_info:
            mapper.map_row({"患者ID": "P001"})
        assert "未加载" in str(exc_info.value)

    def test_map_row_unmapped_columns_preserved(self):
        """测试无法映射的列保留原键名"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        raw_row = {
            "患者ID": "P001",
            "未知列名": "测试值",
        }

        mapped = mapper.map_row(raw_row)

        assert mapped["patient_id"] == "P001"
        assert "未知列名" in mapped
        assert mapped["未知列名"] == "测试值"


class TestMapRows:
    """测试 map_rows 方法"""

    def test_map_rows_multiple(self):
        """测试批量映射多行"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        raw_rows = [
            {"患者ID": "P001", "姓名": "张三", "床号": "101"},
            {"患者ID": "P002", "姓名": "李四", "床号": "102"},
        ]

        mapped_rows = mapper.map_rows(raw_rows)

        assert len(mapped_rows) == 2
        assert mapped_rows[0]["patient_id"] == "P001"
        assert mapped_rows[1]["patient_name"] == "李四"


class TestGetMappingForField:
    """测试 get_mapping_for_field 方法"""

    def test_get_mapping_for_existing_field(self):
        """测试获取已存在的字段映射"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        aliases = mapper.get_mapping_for_field("patient_id")

        assert "患者ID" in aliases
        assert "住院号" in aliases
        assert "patient_id" in aliases

    def test_get_mapping_for_nonexistent_field(self):
        """测试获取不存在的字段映射"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        aliases = mapper.get_mapping_for_field("nonexistent_field")

        assert aliases == []


class TestFindFieldForColumn:
    """测试 find_field_for_column 方法"""

    def test_find_with_chinese_column(self):
        """测试使用中文列名查找"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        standard_field = mapper.find_field_for_column("患者ID")

        assert standard_field == "patient_id"

    def test_find_with_english_column(self):
        """测试使用英文列名查找"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        standard_field = mapper.find_field_for_column("patient_id")

        assert standard_field == "patient_id"

    def test_find_with_alias(self):
        """测试使用别名查找"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        standard_field = mapper.find_field_for_column("住院号")

        assert standard_field == "patient_id"

    def test_find_nonexistent_column(self):
        """测试查找不存在的列名"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        standard_field = mapper.find_field_for_column("不存在的列")

        assert standard_field is None


class TestGetUnmappedColumns:
    """测试 get_unmapped_columns 方法"""

    def test_get_unmapped_columns_with_unmapped(self):
        """测试获取无法映射的列"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        raw_row = {
            "患者ID": "P001",
            "未知列1": "值1",
            "未知列2": "值2",
        }

        unmapped = mapper.get_unmapped_columns(raw_row)

        assert "未知列1" in unmapped
        assert "未知列2" in unmapped
        assert "患者ID" not in unmapped

    def test_get_unmapped_columns_all_mapped(self):
        """测试所有列都能映射的情况"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        raw_row = {
            "患者ID": "P001",
            "姓名": "张三",
        }

        unmapped = mapper.get_unmapped_columns(raw_row)

        assert len(unmapped) == 0


class TestCreateFieldMapper:
    """测试 create_field_mapper 便捷函数"""

    def test_create_field_mapper(self):
        """测试便捷函数"""
        mapper = create_field_mapper(SAMPLE_CONFIG, "standard")

        assert mapper.has_mapping() is True
        assert mapper.get_template_name() == "standard"

        mapped = mapper.map_row({"患者ID": "P001", "姓名": "测试"})
        assert mapped["patient_id"] == "P001"
        assert mapped["patient_name"] == "测试"

    def test_create_field_mapper_default_template(self):
        """测试默认模板"""
        mapper = create_field_mapper(SAMPLE_CONFIG)

        assert mapper.get_template_name() == "standard"


class TestGetStandardFields:
    """测试 get_standard_fields 方法"""

    def test_get_standard_fields_sorted(self):
        """测试获取标准字段列表（排序）"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "standard")

        fields = mapper.get_standard_fields()

        assert fields == sorted(fields)  # 验证已排序
        assert "patient_id" in fields
        assert "patient_name" in fields
        assert "bed_number" in fields


class TestDifferentTemplates:
    """测试不同模板"""

    def test_emergency_template(self):
        """测试急诊模板"""
        mapper = FieldMapper()
        mapper.load_mapping(SAMPLE_CONFIG, "emergency")

        assert mapper.has_mapping() is True
        assert mapper.get_template_name() == "emergency"

        # 急诊模板有特有的 triage_level
        assert "triage_level" in mapper.get_standard_fields()

        # 映射
        raw_row = {"分诊级别": "一级", "患者ID": "E001"}
        mapped = mapper.map_row(raw_row)
        assert mapped["triage_level"] == "一级"
        assert mapped["patient_id"] == "E001"
