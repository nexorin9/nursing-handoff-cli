"""PatientSummary 和 ShiftRecord 数据模型的单元测试"""

from nursing_handoff_cli.models import (
    PatientSummary,
    ShiftRecord,
    create_shift_record_from_raw_data,
)


class TestPatientSummary:
    """PatientSummary 类的单元测试"""

    def test_init_with_all_fields(self):
        """测试完整字段初始化"""
        patient = PatientSummary(
            patient_id="P001",
            name="张三",
            bed="01床",
            diagnosis="肺炎",
            special_orders=["禁食", "吸氧"],
            nursing_level="一级",
            vital_signs_summary="体温38.5℃",
            pending_tasks=["按时服药"],
            notes="过敏史：青霉素",
        )

        assert patient.patient_id == "P001"
        assert patient.name == "张三"
        assert patient.bed == "01床"
        assert patient.diagnosis == "肺炎"
        assert patient.special_orders == ["禁食", "吸氧"]
        assert patient.nursing_level == "一级"
        assert patient.vital_signs_summary == "体温38.5℃"
        assert patient.pending_tasks == ["按时服药"]
        assert patient.notes == "过敏史：青霉素"

    def test_init_with_defaults(self):
        """测试默认字段初始化"""
        patient = PatientSummary()

        assert patient.patient_id is None
        assert patient.name is None
        assert patient.bed is None
        assert patient.diagnosis is None
        assert patient.special_orders == []
        assert patient.nursing_level is None
        assert patient.vital_signs_summary is None
        assert patient.pending_tasks == []
        assert patient.notes is None

    def test_from_dict_standard_keys(self):
        """测试从标准键名字典构造"""
        data = {
            "patient_id": "P002",
            "name": "李四",
            "bed": "02床",
            "diagnosis": "糖尿病",
            "special_orders": ["胰岛素",
 "监测血糖"],
            "nursing_level": "二级",
            "vital_signs_summary": "血糖8.5mmol/L",
            "pending_tasks": ["测血糖tid"],
            "notes": "糖尿病史5年",
        }
        patient = PatientSummary.from_dict(data)

        assert patient.patient_id == "P002"
        assert patient.name == "李四"
        assert patient.bed == "02床"
        assert patient.diagnosis == "糖尿病"
        assert patient.nursing_level == "二级"

    def test_from_dict_chinese_keys(self):
        """测试从中文键名字典构造"""
        data = {
            "患者ID": "P003",
            "患者姓名": "王五",
            "床号": "03床",
            "诊断": "高血压",
            "特殊医嘱": ["监测血压"],
            "护理级别": "一级",
            "生命体征摘要": "血压150/95mmHg",
            "待办事项": ["口服降压药"],
            "备注": "既往高血压史10年",
        }
        patient = PatientSummary.from_dict(data)

        assert patient.patient_id == "P003"
        assert patient.name == "王五"
        assert patient.bed == "03床"
        assert patient.diagnosis == "高血压"
        assert patient.nursing_level == "一级"

    def test_from_dict_partial_data(self):
        """测试从部分数据字典构造"""
        data = {
            "姓名": "赵六",
            "床号": "04床",
        }
        patient = PatientSummary.from_dict(data)

        assert patient.name == "赵六"
        assert patient.bed == "04床"
        assert patient.patient_id is None
        assert patient.diagnosis is None

    def test_validate_required_fields(self):
        """测试必填字段验证"""
        # 缺少姓名和床号
        patient = PatientSummary(nursing_level="一级")
        errors = patient.validate()
        assert "患者姓名不能为空" in errors
        assert "床号不能为空" in errors

    def test_validate_success(self):
        """测试验证成功"""
        patient = PatientSummary(
            name="张三",
            bed="01床",
            nursing_level="一级",
        )
        errors = patient.validate()
        assert errors == []

    def test_to_dict(self):
        """测试转换为字典"""
        patient = PatientSummary(
            patient_id="P001",
            name="张三",
            bed="01床",
            diagnosis="肺炎",
            special_orders=["禁食"],
            nursing_level="一级",
            vital_signs_summary="体温38.5℃",
            pending_tasks=["按时服药"],
            notes="过敏史：青霉素",
        )
        result = patient.to_dict()

        assert result["patient_id"] == "P001"
        assert result["name"] == "张三"
        assert result["bed"] == "01床"
        assert result["diagnosis"] == "肺炎"
        assert result["special_orders"] == ["禁食"]
        assert result["nursing_level"] == "一级"
        assert result["vital_signs_summary"] == "体温38.5℃"
        assert result["pending_tasks"] == ["按时服药"]
        assert result["notes"] == "过敏史：青霉素"

    def test_repr(self):
        """测试字符串表示"""
        patient = PatientSummary(
            name="张三",
            bed="01床",
            diagnosis="肺炎",
            nursing_level="一级",
        )
        repr_str = repr(patient)
        assert "张三" in repr_str
        assert "01床" in repr_str
        assert "肺炎" in repr_str
        assert "一级" in repr_str


class TestShiftRecord:
    """ShiftRecord 类的单元测试"""

    def test_init_with_all_fields(self):
        """测试完整字段初始化"""
        patient1 = PatientSummary(name="张三", bed="01床", nursing_level="一级")
        patient2 = PatientSummary(name="李四", bed="02床", nursing_level="二级")

        shift = ShiftRecord(
            date="2026-04-08",
            shift_type="morning",
            department="内科",
            nurses=["护士A", "护士B"],
            patients=[patient1, patient2],
            general_notes="今日有新入院患者",
            shift_start="08:00",
            shift_end="16:00",
        )

        assert shift.date == "2026-04-08"
        assert shift.shift_type == "morning"
        assert shift.department == "内科"
        assert shift.nurses == ["护士A", "护士B"]
        assert len(shift.patients) == 2
        assert shift.general_notes == "今日有新入院患者"
        assert shift.shift_start == "08:00"
        assert shift.shift_end == "16:00"

    def test_init_with_defaults(self):
        """测试默认字段初始化"""
        shift = ShiftRecord()

        assert shift.date is None
        assert shift.shift_type is None
        assert shift.department is None
        assert shift.nurses == []
        assert shift.patients == []
        assert shift.general_notes is None
        assert shift.shift_start is None
        assert shift.shift_end is None

    def test_from_dict_standard_keys(self):
        """测试从标准键名字典构造"""
        data = {
            "date": "2026-04-08",
            "shift_type": "afternoon",
            "department": "外科",
            "nurses": ["护士C"],
            "patients": [
                {"name": "王五", "bed": "05床", "nursing_level": "一级"},
            ],
            "general_notes": "手术患者注意",
            "shift_start": "16:00",
            "shift_end": "00:00",
        }
        shift = ShiftRecord.from_dict(data)

        assert shift.date == "2026-04-08"
        assert shift.shift_type == "afternoon"
        assert shift.department == "外科"
        assert shift.nurses == ["护士C"]
        assert len(shift.patients) == 1
        assert shift.patients[0].name == "王五"
        assert shift.shift_start == "16:00"
        assert shift.shift_end == "00:00"

    def test_from_dict_chinese_keys(self):
        """测试从中文键名字典构造"""
        data = {
            "日期": "2026-04-08",
            "班次": "night",
            "科室": "ICU",
            "值班护士": ["护士D"],
            "患者列表": [
                {"患者姓名": "赵六", "床号": "06床", "护理级别": "特级"},
            ],
            "总体备注": "重症患者密切观察",
        }
        shift = ShiftRecord.from_dict(data)

        assert shift.date == "2026-04-08"
        assert shift.shift_type == "night"
        assert shift.department == "ICU"
        assert shift.nurses == ["护士D"]
        assert len(shift.patients) == 1
        assert shift.patients[0].name == "赵六"
        assert shift.general_notes == "重症患者密切观察"

    def test_from_dict_with_patient_summary_objects(self):
        """测试从包含 PatientSummary 对象的字典构造"""
        patient = PatientSummary(name="张三", bed="01床", nursing_level="一级")
        data = {
            "date": "2026-04-08",
            "shift_type": "morning",
            "department": "内科",
            "patients": [patient],
        }
        shift = ShiftRecord.from_dict(data)

        assert len(shift.patients) == 1
        assert isinstance(shift.patients[0], PatientSummary)
        assert shift.patients[0].name == "张三"

    def test_validate_required_fields(self):
        """测试必填字段验证"""
        shift = ShiftRecord(patients=[])
        errors = shift.validate()

        assert "日期不能为空" in errors
        assert "班次不能为空" in errors
        assert "科室不能为空" in errors

    def test_validate_patients(self):
        """测试患者验证"""
        patient = PatientSummary(nursing_level="一级")  # 缺少姓名和床号
        shift = ShiftRecord(
            date="2026-04-08",
            shift_type="morning",
            department="内科",
            patients=[patient],
        )
        errors = shift.validate()

        assert any("患者 1" in err and "患者姓名不能为空" in err for err in errors)
        assert any("患者 1" in err and "床号不能为空" in err for err in errors)

    def test_validate_success(self):
        """测试验证成功"""
        patient = PatientSummary(name="张三", bed="01床", nursing_level="一级")
        shift = ShiftRecord(
            date="2026-04-08",
            shift_type="morning",
            department="内科",
            patients=[patient],
        )
        errors = shift.validate()
        assert errors == []

    def test_to_dict(self):
        """测试转换为字典"""
        patient = PatientSummary(
            name="张三",
            bed="01床",
            nursing_level="一级",
        )
        shift = ShiftRecord(
            date="2026-04-08",
            shift_type="morning",
            department="内科",
            nurses=["护士A"],
            patients=[patient],
            general_notes="新患者入院",
        )
        result = shift.to_dict()

        assert result["date"] == "2026-04-08"
        assert result["shift_type"] == "morning"
        assert result["department"] == "内科"
        assert result["nurses"] == ["护士A"]
        assert len(result["patients"]) == 1
        assert result["general_notes"] == "新患者入院"

    def test_get_patient_count(self):
        """测试获取患者数量"""
        patient1 = PatientSummary(name="张三", bed="01床", nursing_level="一级")
        patient2 = PatientSummary(name="李四", bed="02床", nursing_level="二级")
        patient3 = PatientSummary(name="王五", bed="03床", nursing_level="三级")

        shift = ShiftRecord(patients=[patient1, patient2, patient3])
        assert shift.get_patient_count() == 3

    def test_get_patient_count_empty(self):
        """测试空患者列表"""
        shift = ShiftRecord()
        assert shift.get_patient_count() == 0

    def test_get_critical_patients(self):
        """测试获取重点关注患者"""
        patient1 = PatientSummary(name="张三", bed="01床", nursing_level="病危")
        patient2 = PatientSummary(name="李四", bed="02床", nursing_level="二级")
        patient3 = PatientSummary(name="王五", bed="03床", nursing_level="病重")
        patient4 = PatientSummary(name="赵六", bed="04床", nursing_level="三级")

        shift = ShiftRecord(patients=[patient1, patient2, patient3, patient4])
        critical = shift.get_critical_patients()

        assert len(critical) == 2
        assert critical[0].name == "张三"
        assert critical[1].name == "王五"

    def test_get_critical_patients_icu(self):
        """测试获取 ICU 重点患者（特级护理）"""
        patient1 = PatientSummary(name="张三", bed="01床", nursing_level="特级")
        patient2 = PatientSummary(name="李四", bed="02床", nursing_level="一级")

        shift = ShiftRecord(patients=[patient1, patient2])
        critical = shift.get_critical_patients()

        assert len(critical) == 1
        assert critical[0].name == "张三"

    def test_get_critical_patients_none(self):
        """测试无重点患者"""
        patient1 = PatientSummary(name="张三", bed="01床", nursing_level="二级")
        patient2 = PatientSummary(name="李四", bed="02床", nursing_level="三级")

        shift = ShiftRecord(patients=[patient1, patient2])
        critical = shift.get_critical_patients()

        assert len(critical) == 0

    def test_repr(self):
        """测试字符串表示"""
        patient = PatientSummary(name="张三", bed="01床", nursing_level="一级")
        shift = ShiftRecord(
            date="2026-04-08",
            shift_type="morning",
            department="内科",
            patients=[patient],
        )
        repr_str = repr(shift)

        assert "2026-04-08" in repr_str
        assert "morning" in repr_str
        assert "内科" in repr_str
        assert "1" in repr_str


class TestCreateShiftRecordFromRawData:
    """create_shift_record_from_raw_data 函数的单元测试"""

    def test_create_shift_record(self):
        """测试从原始数据创建 ShiftRecord"""
        raw_data = [
            {
                "患者姓名": "张三",
                "床号": "01床",
                "护理级别": "一级",
                "诊断": "肺炎",
                "特殊医嘱": "禁食",
                "待办事项": "按时服药",
            },
            {
                "患者姓名": "李四",
                "床号": "02床",
                "护理级别": "二级",
                "诊断": "糖尿病",
            },
        ]

        shift = create_shift_record_from_raw_data(
            raw_data=raw_data,
            date="2026-04-08",
            shift_type="morning",
            department="内科",
            nurses=["护士A", "护士B"],
        )

        assert shift.date == "2026-04-08"
        assert shift.shift_type == "morning"
        assert shift.department == "内科"
        assert shift.nurses == ["护士A", "护士B"]
        assert len(shift.patients) == 2
        assert shift.patients[0].name == "张三"
        assert shift.patients[0].bed == "01床"
        assert shift.patients[0].nursing_level == "一级"
        assert shift.patients[1].name == "李四"
        assert shift.patients[1].bed == "02床"

    def test_create_shift_record_empty_data(self):
        """测试空数据创建 ShiftRecord"""
        shift = create_shift_record_from_raw_data(
            raw_data=[],
            date="2026-04-08",
            shift_type="afternoon",
            department="外科",
        )

        assert shift.date == "2026-04-08"
        assert shift.shift_type == "afternoon"
        assert shift.department == "外科"
        assert len(shift.patients) == 0

    def test_create_shift_record_default_department(self):
        """测试默认科室"""
        raw_data = [{"患者姓名": "张三", "床号": "01床", "护理级别": "一级"}]

        shift = create_shift_record_from_raw_data(
            raw_data=raw_data,
            date="2026-04-08",
            shift_type="morning",
        )

        assert shift.department == "内科"

    def test_create_shift_record_default_nurses(self):
        """测试默认护士列表"""
        raw_data = [{"患者姓名": "张三", "床号": "01床", "护理级别": "一级"}]

        shift = create_shift_record_from_raw_data(
            raw_data=raw_data,
            date="2026-04-08",
            shift_type="morning",
        )

        assert shift.nurses == []
