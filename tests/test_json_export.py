"""单元测试：JSON 格式导出"""

import json
from datetime import datetime

from nursing_handoff_cli.models import PatientSummary, ShiftRecord
from nursing_handoff_cli.summary_engine import generate_json_summary


class TestGenerateJsonSummary:
    """测试 generate_json_summary 函数"""

    def test_generate_json_summary_basic(self):
        """测试基本的 JSON 生成"""
        patient = PatientSummary(
            patient_id="P001",
            name="张三",
            bed="1床",
            diagnosis="肺炎",
            nursing_level="一级护理",
            special_orders=["监测血压", "清淡饮食"],
            pending_tasks=["下午输液"],
            notes="患者情绪稳定",
        )

        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="morning",
            department="内科",
            nurses=["护士A", "护士B"],
            patients=[patient],
            shift_start="08:00",
            shift_end="16:00",
            general_notes="今日出院1人",
        )

        result = generate_json_summary(shift_record)

        # 验证顶层结构
        assert "version" in result
        assert result["version"] == "1.0"
        assert "generated_at" in result
        assert "shift_info" in result
        assert "patients" in result

    def test_generate_json_summary_shift_info(self):
        """测试班次信息结构"""
        patient = PatientSummary(
            name="张三",
            bed="1床",
            nursing_level="一级护理",
        )

        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="morning",
            department="内科",
            nurses=["护士A", "护士B"],
            patients=[patient],
            shift_start="08:00",
            shift_end="16:00",
            general_notes="测试备注",
        )

        result = generate_json_summary(shift_record)

        shift_info = result["shift_info"]
        assert shift_info["date"] == "2026-04-09"
        assert shift_info["shift_type"] == "morning"
        assert shift_info["shift_name"] == "上午班"
        assert shift_info["department"] == "内科"
        assert shift_info["nurses"] == ["护士A", "护士B"]
        assert shift_info["shift_start"] == "08:00"
        assert shift_info["shift_end"] == "16:00"
        assert shift_info["patient_count"] == 1
        assert shift_info["general_notes"] == "测试备注"

    def test_generate_json_summary_shift_names(self):
        """测试不同班次的名称映射"""
        patient = PatientSummary(name="张三", bed="1床", nursing_level="一级")

        for shift_type, expected_name in [
            ("morning", "上午班"),
            ("afternoon", "下午班"),
            ("night", "夜班"),
        ]:
            shift_record = ShiftRecord(
                date="2026-04-09",
                shift_type=shift_type,
                department="内科",
                patients=[patient],
            )
            result = generate_json_summary(shift_record)
            assert result["shift_info"]["shift_name"] == expected_name

    def test_generate_json_summary_patient_info(self):
        """测试患者信息结构"""
        patient = PatientSummary(
            patient_id="P001",
            name="张三",
            bed="1床",
            diagnosis="肺炎",
            nursing_level="一级护理",
            vital_signs_summary="体温36.8℃, 脉搏75次/分",
            special_orders=["监测血压", "清淡饮食"],
            pending_tasks=["下午输液", "晚间雾化"],
            notes="患者情绪稳定",
        )

        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="morning",
            department="内科",
            patients=[patient],
        )

        result = generate_json_summary(shift_record)

        assert len(result["patients"]) == 1
        p = result["patients"][0]
        assert p["index"] == 1
        assert p["patient_id"] == "P001"
        assert p["name"] == "张三"
        assert p["bed"] == "1床"
        assert p["diagnosis"] == "肺炎"
        assert p["nursing_level"] == "一级护理"
        assert p["vital_signs_summary"] == "体温36.8℃, 脉搏75次/分"
        assert p["special_orders"] == ["监测血压", "清淡饮食"]
        assert p["pending_tasks"] == ["下午输液", "晚间雾化"]
        assert p["notes"] == "患者情绪稳定"

    def test_generate_json_summary_multiple_patients(self):
        """测试多患者情况"""
        patients = [
            PatientSummary(name="张三", bed="1床", nursing_level="一级护理"),
            PatientSummary(name="李四", bed="2床", nursing_level="二级护理"),
            PatientSummary(name="王五", bed="3床", nursing_level="特级护理"),
        ]

        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="morning",
            department="内科",
            patients=patients,
        )

        result = generate_json_summary(shift_record)

        assert len(result["patients"]) == 3
        assert result["shift_info"]["patient_count"] == 3
        assert result["patients"][0]["name"] == "张三"
        assert result["patients"][1]["name"] == "李四"
        assert result["patients"][2]["name"] == "王五"
        assert result["patients"][0]["index"] == 1
        assert result["patients"][1]["index"] == 2
        assert result["patients"][2]["index"] == 3

    def test_generate_json_summary_empty_patients(self):
        """测试空患者列表"""
        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="morning",
            department="内科",
            patients=[],
        )

        result = generate_json_summary(shift_record)

        assert result["patients"] == []
        assert result["shift_info"]["patient_count"] == 0

    def test_generate_json_summary_empty_fields(self):
        """测试空字段处理"""
        patient = PatientSummary(
            name="张三",
            bed="1床",
            nursing_level="一级护理",
        )

        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="morning",
            department="内科",
            patients=[patient],
        )

        result = generate_json_summary(shift_record)

        p = result["patients"][0]
        assert p["patient_id"] == ""
        assert p["diagnosis"] == ""
        assert p["vital_signs_summary"] == ""
        assert p["special_orders"] == []
        assert p["pending_tasks"] == []
        assert p["notes"] == ""

    def test_generate_json_summary_special_characters(self):
        """测试特殊字符处理"""
        patient = PatientSummary(
            name="张三",
            bed="1床",
            nursing_level="一级护理",
            special_orders=['测试"引号"', "换行\n测试", "tab\t测试"],
            notes="备注\n换行",
        )

        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="morning",
            department="内科",
            patients=[patient],
        )

        result = generate_json_summary(shift_record)

        # JSON 应该能正常序列化（不抛异常）
        json_str = json.dumps(result, ensure_ascii=False, indent=2)
        assert isinstance(json_str, str)

    def test_generate_json_summary_is_valid_json(self):
        """测试生成的是有效的 JSON"""
        patient = PatientSummary(
            patient_id="P001",
            name="张三",
            bed="1床",
            diagnosis="肺炎",
            nursing_level="一级护理",
            special_orders=["监测血压"],
            pending_tasks=["下午输液"],
            notes="患者情绪稳定",
        )

        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="morning",
            department="内科",
            nurses=["护士A"],
            patients=[patient],
            shift_start="08:00",
            shift_end="16:00",
            general_notes="测试",
        )

        result = generate_json_summary(shift_record)

        # 验证可以序列化为有效的 JSON
        json_str = json.dumps(result, ensure_ascii=False, indent=2)

        # 验证可以反序列化
        parsed = json.loads(json_str)
        assert parsed["version"] == "1.0"
        assert parsed["shift_info"]["date"] == "2026-04-09"
        assert len(parsed["patients"]) == 1

    def test_generate_json_summary_generated_at_format(self):
        """测试生成时间格式"""
        patient = PatientSummary(name="张三", bed="1床", nursing_level="一级护理")
        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="morning",
            department="内科",
            patients=[patient],
        )

        result = generate_json_summary(shift_record)

        # 验证时间格式可以解析
        generated_at = result["generated_at"]
        assert isinstance(generated_at, str)
        # 应该可以解析为 datetime（格式：YYYY-MM-DD HH:MM:SS）
        datetime.strptime(generated_at, "%Y-%m-%d %H:%M:%S")


class TestJsonExportIntegration:
    """测试 JSON 导出的集成场景"""

    def test_export_morning_shift(self):
        """测试早班导出"""
        patients = [
            PatientSummary(name="患者1", bed="1床", nursing_level="一级"),
            PatientSummary(name="患者2", bed="2床", nursing_level="二级"),
        ]
        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="morning",
            department="内科",
            nurses=["护士A", "护士B"],
            patients=patients,
            shift_start="08:00",
            shift_end="16:00",
        )

        result = generate_json_summary(shift_record)

        assert result["shift_info"]["shift_type"] == "morning"
        assert result["shift_info"]["shift_name"] == "上午班"
        assert len(result["patients"]) == 2

    def test_export_afternoon_shift(self):
        """测试下午班导出"""
        patient = PatientSummary(name="患者1", bed="1床", nursing_level="一级")
        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="afternoon",
            department="急诊",
            patients=[patient],
        )

        result = generate_json_summary(shift_record)

        assert result["shift_info"]["shift_type"] == "afternoon"
        assert result["shift_info"]["shift_name"] == "下午班"

    def test_export_night_shift(self):
        """测试夜班导出"""
        patient = PatientSummary(name="患者1", bed="1床", nursing_level="一级")
        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="night",
            department="ICU",
            patients=[patient],
        )

        result = generate_json_summary(shift_record)

        assert result["shift_info"]["shift_type"] == "night"
        assert result["shift_info"]["shift_name"] == "夜班"

    def test_export_empty_nurses(self):
        """测试空护士列表"""
        patient = PatientSummary(name="患者1", bed="1床", nursing_level="一级")
        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="morning",
            department="内科",
            patients=[patient],
        )

        result = generate_json_summary(shift_record)

        assert result["shift_info"]["nurses"] == []

    def test_export_with_pending_tasks(self):
        """测试待办事项"""
        patient = PatientSummary(
            name="患者1",
            bed="1床",
            nursing_level="一级",
            pending_tasks=["测血压", "输液", "雾化"],
        )
        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="morning",
            department="内科",
            patients=[patient],
        )

        result = generate_json_summary(shift_record)

        assert len(result["patients"][0]["pending_tasks"]) == 3
        assert "测血压" in result["patients"][0]["pending_tasks"]

    def test_export_critical_patient_identification(self):
        """测试危重患者标记"""
        patients = [
            PatientSummary(name="普通患者", bed="1床", nursing_level="二级"),
            PatientSummary(name="危重患者", bed="2床", nursing_level="特级护理"),
        ]
        shift_record = ShiftRecord(
            date="2026-04-09",
            shift_type="morning",
            department="内科",
            patients=patients,
        )

        result = generate_json_summary(shift_record)

        # 第二个患者应该是危重护理级别
        assert result["patients"][1]["nursing_level"] == "特级护理"
        assert result["patients"][1]["name"] == "危重患者"
