"""摘要引擎的单元测试"""

import pytest
from nursing_handoff_cli.summary_engine import (
    VitalSignsExtractor,
    extract_vital_signs_summary,
    extract_special_orders,
    extract_pending_tasks,
    detect_critical_patients,
    get_critical_patient_names,
    generate_patient_summary_from_records,
    group_records_by_patient,
    generate_shift_summary,
    generate_shift_summary_with_auto_detect,
    SummaryEngineError,
)
from nursing_handoff_cli.models import PatientSummary, ShiftRecord


class TestVitalSignsExtractor:
    """VitalSignsExtractor 类的单元测试"""

    def test_extract_temperature_normal(self):
        """测试提取正常体温"""
        records = [
            {"体温": "36.8"},
            {"体温": "37.0"},
            {"体温": "36.5"},
        ]
        result = VitalSignsExtractor.extract_temperature(records)
        assert result == "36.5"

    def test_extract_temperature_with_unit(self):
        """测试提取带单位的体温"""
        records = [{"体温": "37.5℃"}]
        result = VitalSignsExtractor.extract_temperature(records)
        assert result == "37.5℃"

    def test_extract_temperature_empty(self):
        """测试空记录"""
        records = [{}, {"其他": "数据"}]
        result = VitalSignsExtractor.extract_temperature(records)
        assert result is None

    def test_extract_temperature_no_matching_key(self):
        """测试没有匹配的键"""
        records = [{"temp": "36.8"}]
        result = VitalSignsExtractor.extract_temperature(records)
        assert result == "36.8"

    def test_extract_pulse_normal(self):
        """测试提取脉搏"""
        records = [{"脉搏": "78"}, {"脉搏": "82"}]
        result = VitalSignsExtractor.extract_pulse(records)
        assert result == "82"

    def test_extract_pulse_with_heart_rate(self):
        """测试从 heart_rate 字段提取"""
        records = [{"heart_rate": "75"}]
        result = VitalSignsExtractor.extract_pulse(records)
        assert result == "75"

    def test_extract_blood_pressure(self):
        """测试提取血压"""
        records = [{"血压": "120/80"}, {"血压": "130/85"}]
        result = VitalSignsExtractor.extract_blood_pressure(records)
        assert result == "130/85"

    def test_extract_blood_pressure_bp_alias(self):
        """测试从 bp 别名字段提取"""
        records = [{"bp": "115/75"}]
        result = VitalSignsExtractor.extract_blood_pressure(records)
        assert result == "115/75"

    def test_extract_spo2(self):
        """测试提取血氧饱和度"""
        records = [{"血氧饱和度": "98"}, {"spo2": "96"}]
        result = VitalSignsExtractor.extract_spo2(records)
        assert result == "96"

    def test_is_abnormal_temperature_high(self):
        """测试高温异常判定"""
        assert VitalSignsExtractor.is_abnormal_temperature("38.0") is True
        assert VitalSignsExtractor.is_abnormal_temperature("37.4") is False

    def test_is_abnormal_temperature_low(self):
        """测试低温异常判定"""
        assert VitalSignsExtractor.is_abnormal_temperature("35.5") is True
        assert VitalSignsExtractor.is_abnormal_temperature("36.5") is False

    def test_is_abnormal_pulse_high(self):
        """测试脉搏过高"""
        assert VitalSignsExtractor.is_abnormal_pulse("110") is True
        assert VitalSignsExtractor.is_abnormal_pulse("95") is False

    def test_is_abnormal_pulse_low(self):
        """测试脉搏过低"""
        assert VitalSignsExtractor.is_abnormal_pulse("50") is True
        assert VitalSignsExtractor.is_abnormal_pulse("65") is False

    def test_is_abnormal_blood_pressure(self):
        """测试血压异常判定"""
        assert VitalSignsExtractor.is_abnormal_blood_pressure("150/95") is True
        assert VitalSignsExtractor.is_abnormal_blood_pressure("120/80") is False
        assert VitalSignsExtractor.is_abnormal_blood_pressure("85/55") is True

    def test_is_abnormal_spo2(self):
        """测试血氧异常判定"""
        assert VitalSignsExtractor.is_abnormal_spo2("94") is True
        assert VitalSignsExtractor.is_abnormal_spo2("98") is False


class TestExtractVitalSignsSummary:
    """extract_vital_signs_summary 函数的测试"""

    def test_normal_records(self):
        """测试正常记录"""
        records = [
            {"体温": "36.8", "脉搏": "78", "血压": "120/80", "血氧饱和度": "98"},
        ]
        result = extract_vital_signs_summary(records)
        assert "体温36.8" in result
        assert "脉搏78" in result
        assert "血压120/80" in result
        assert "血氧98" in result

    def test_abnormal_values_marked(self):
        """测试异常值被标记"""
        records = [
            {"体温": "38.5", "脉搏": "110", "血压": "150/95"},
        ]
        result = extract_vital_signs_summary(records)
        assert "⚠️异常" in result

    def test_empty_records(self):
        """测试空记录"""
        result = extract_vital_signs_summary([])
        assert result == "--"

    def test_partial_records(self):
        """测试部分字段有值"""
        records = [{"体温": "36.8"}]
        result = extract_vital_signs_summary(records)
        assert "体温36.8" in result
        assert "脉搏" not in result


class TestExtractSpecialOrders:
    """extract_special_orders 函数的测试"""

    def test_string_orders_with_comma(self):
        """测试逗号分隔的字符串医嘱"""
        records = [{"特殊医嘱": "禁食，吸氧，心电监护"}]
        result = extract_special_orders(records)
        assert "禁食" in result
        assert "吸氧" in result
        assert "心电监护" in result

    def test_string_orders_with_chinese_comma(self):
        """测试中文顿号分隔的字符串医嘱"""
        records = [{"special_orders": "禁食、吸氧、监测血压"}]
        result = extract_special_orders(records)
        assert "禁食" in result
        assert "吸氧" in result

    def test_list_orders(self):
        """测试列表格式医嘱"""
        records = [{"特殊医嘱": ["禁食", "吸氧"]}]
        result = extract_special_orders(records)
        assert "禁食" in result
        assert "吸氧" in result

    def test_no_orders(self):
        """测试无医嘱"""
        records = [{"特殊医嘱": "无"}, {}]
        result = extract_special_orders(records)
        assert len(result) == 0

    def test_filter_none_and_empty(self):
        """测试过滤空值"""
        records = [{"特殊医嘱": "禁食"}, {"特殊医嘱": None}, {"特殊医嘱": ""}]
        result = extract_special_orders(records)
        assert "禁食" in result
        assert len(result) == 1

    def test_multiple_records_merge(self):
        """测试多条记录合并"""
        records = [
            {"特殊医嘱": "禁食"},
            {"特殊医嘱": "吸氧"},
            {"特殊医嘱": "禁食"},  # 重复
        ]
        result = extract_special_orders(records)
        assert "禁食" in result
        assert "吸氧" in result
        assert len(result) == 2


class TestExtractPendingTasks:
    """extract_pending_tasks 函数的测试"""

    def test_string_tasks(self):
        """测试字符串格式待办"""
        records = [{"待办事项": "按时翻身，记录出入量"}]
        result = extract_pending_tasks(records)
        assert "按时翻身" in result
        assert "记录出入量" in result

    def test_list_tasks(self):
        """测试列表格式待办"""
        records = [{"pending_tasks": ["测血糖", "给药"]}]
        result = extract_pending_tasks(records)
        assert "测血糖" in result
        assert "给药" in result

    def test_no_tasks(self):
        """测试无待办"""
        records = [{"待办事项": "无"}, {}]
        result = extract_pending_tasks(records)
        assert len(result) == 0


class TestDetectCriticalPatients:
    """detect_critical_patients 函数的测试"""

    def test_critical_by_nursing_level(self):
        """测试通过护理级别识别"""
        patients = [
            PatientSummary(name="张三", bed="01床", nursing_level="病危"),
            PatientSummary(name="李四", bed="02床", nursing_level="二级"),
            PatientSummary(name="王五", bed="03床", nursing_level="病重"),
        ]
        result = detect_critical_patients(patients)
        assert len(result) == 2
        assert result[0].name == "张三"
        assert result[1].name == "王五"

    def test_critical_by_diagnosis(self):
        """测试通过诊断识别"""
        patients = [
            PatientSummary(name="张三", bed="01床", nursing_level="二级", diagnosis="急性心梗"),
            PatientSummary(name="李四", bed="02床", nursing_level="二级", diagnosis="普通感冒"),
        ]
        result = detect_critical_patients(patients)
        assert len(result) == 1
        assert result[0].name == "张三"

    def test_critical_by_special_orders(self):
        """测试通过特殊医嘱识别"""
        patients = [
            PatientSummary(
                name="张三",
                bed="01床",
                nursing_level="二级",
                special_orders=["心电监护", "卧床休息"]
            ),
            PatientSummary(
                name="李四",
                bed="02床",
                nursing_level="二级",
                special_orders=["普通护理"]
            ),
        ]
        result = detect_critical_patients(patients)
        assert len(result) == 1
        assert result[0].name == "张三"

    def test_no_critical_patients(self):
        """测试无重点患者"""
        patients = [
            PatientSummary(name="张三", bed="01床", nursing_level="二级"),
            PatientSummary(name="李四", bed="02床", nursing_level="三级"),
        ]
        result = detect_critical_patients(patients)
        assert len(result) == 0

    def test_get_critical_patient_names(self):
        """测试获取重点患者名称"""
        patients = [
            PatientSummary(name="张三", bed="01床", nursing_level="病危"),
            PatientSummary(name="李四", bed="02床", nursing_level="二级"),
        ]
        result = get_critical_patient_names(patients)
        assert "01床 张三" in result
        assert "02床 李四" not in result


class TestGeneratePatientSummaryFromRecords:
    """generate_patient_summary_from_records 函数的测试"""

    def test_basic_conversion(self):
        """测试基本转换"""
        records = [
            {
                "床号": "01床",
                "患者姓名": "张三",
                "护理级别": "一级",
                "诊断": "肺炎",
                "体温": "36.8",
                "脉搏": "78",
            }
        ]
        result = generate_patient_summary_from_records(records)
        assert result.name == "张三"
        assert result.bed == "01床"
        assert result.nursing_level == "一级"
        assert result.diagnosis == "肺炎"
        assert "36.8" in result.vital_signs_summary
        assert "78" in result.vital_signs_summary

    def test_multiple_records_merge(self):
        """测试多条记录合并"""
        records = [
            {"床号": "01床", "患者姓名": "张三", "体温": "36.8"},
            {"床号": "01床", "患者姓名": "张三", "体温": "37.0"},
            {"床号": "01床", "患者姓名": "张三", "体温": "36.5"},
        ]
        result = generate_patient_summary_from_records(records)
        # 应该取最新的（最后一条）
        assert "36.5" in result.vital_signs_summary

    def test_special_orders_extraction(self):
        """测试特殊医嘱提取"""
        records = [
            {"床号": "01床", "患者姓名": "张三", "特殊医嘱": "禁食"},
            {"床号": "01床", "患者姓名": "张三", "特殊医嘱": "吸氧"},
        ]
        result = generate_patient_summary_from_records(records)
        assert "禁食" in result.special_orders
        assert "吸氧" in result.special_orders

    def test_empty_records(self):
        """测试空记录"""
        result = generate_patient_summary_from_records([])
        assert result.name is None
        assert result.bed is None


class TestGroupRecordsByPatient:
    """group_records_by_patient 函数的测试"""

    def test_grouping(self):
        """测试分组"""
        records = [
            {"床号": "01床", "患者姓名": "张三", "体温": "36.8"},
            {"床号": "02床", "患者姓名": "李四", "体温": "37.0"},
            {"床号": "01床", "患者姓名": "张三", "体温": "36.5"},
        ]
        result = group_records_by_patient(records)
        assert len(result) == 2
        assert len(result["01床_张三"]) == 2
        assert len(result["02床_李四"]) == 1

    def test_empty_records(self):
        """测试空列表"""
        result = group_records_by_patient([])
        assert len(result) == 0


class TestGenerateShiftSummary:
    """generate_shift_summary 函数的测试"""

    def test_generate_plain_template(self):
        """测试生成纯文本模板"""
        patient = PatientSummary(
            name="张三",
            bed="01床",
            nursing_level="一级",
            diagnosis="肺炎",
            vital_signs_summary="体温36.8℃",
        )
        shift = ShiftRecord(
            date="2026-04-08",
            shift_type="morning",
            department="内科",
            nurses=["护士A"],
            patients=[patient],
        )
        result = generate_shift_summary(shift, "plain")
        assert "张三" in result
        assert "01床" in result
        assert "肺炎" in result

    def test_generate_md_template(self):
        """测试生成 Markdown 模板"""
        patient = PatientSummary(
            name="张三",
            bed="01床",
            nursing_level="一级",
        )
        shift = ShiftRecord(
            date="2026-04-08",
            shift_type="morning",
            department="内科",
            patients=[patient],
        )
        result = generate_shift_summary(shift, "md")
        assert "张三" in result
        assert "01床" in result


class TestGenerateShiftSummaryWithAutoDetect:
    """generate_shift_summary_with_auto_detect 函数的测试"""

    def test_auto_generate(self):
        """测试自动生成"""
        records = [
            {
                "床号": "01床",
                "患者姓名": "张三",
                "护理级别": "一级",
                "诊断": "肺炎",
                "体温": "36.8",
                "特殊医嘱": "无",
            },
        ]
        result = generate_shift_summary_with_auto_detect(
            records,
            date="2026-04-08",
            shift_type="morning",
            department="内科",
            nurses=["护士A"],
            template_name="plain",
        )
        assert "张三" in result
        assert "01床" in result
        assert "肺炎" in result
