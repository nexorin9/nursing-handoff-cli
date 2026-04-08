"""护理记录数据模型 - 定义班次记录和患者摘要数据结构"""

from typing import List, Optional, Dict, Any


class ModelsError(Exception):
    """数据模型相关错误的基类"""
    pass


class ValidationError(ModelsError):
    """数据验证错误"""
    pass


class PatientSummary:
    """
    患者摘要数据模型

    表示单个患者在一次交班中的关键信息摘要
    """

    def __init__(
        self,
        patient_id: Optional[str] = None,
        name: Optional[str] = None,
        bed: Optional[str] = None,
        diagnosis: Optional[str] = None,
        special_orders: Optional[List[str]] = None,
        nursing_level: Optional[str] = None,
        vital_signs_summary: Optional[str] = None,
        pending_tasks: Optional[List[str]] = None,
        notes: Optional[str] = None,
    ):
        self.patient_id = patient_id
        self.name = name
        self.bed = bed
        self.diagnosis = diagnosis
        self.special_orders = special_orders or []
        self.nursing_level = nursing_level
        self.vital_signs_summary = vital_signs_summary
        self.pending_tasks = pending_tasks or []
        self.notes = notes

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PatientSummary":
        """
        从字典构造 PatientSummary 实例

        Args:
            data: 包含患者信息的字典

        Returns:
            PatientSummary 实例
        """
        return cls(
            patient_id=data.get("patient_id") or data.get("患者ID") or data.get("patientid"),
            name=data.get("name") or data.get("患者姓名") or data.get("姓名") or data.get("patient_name"),
            bed=data.get("bed") or data.get("床号") or data.get("bed_number"),
            diagnosis=data.get("diagnosis") or data.get("诊断") or data.get("diagnosis_text"),
            special_orders=data.get("special_orders") or data.get("特殊医嘱") or data.get("special_orders_list"),
            nursing_level=data.get("nursing_level") or data.get("护理级别") or data.get("nursing_level_text"),
            vital_signs_summary=data.get("vital_signs_summary") or data.get("生命体征摘要") or data.get("vital_signs"),
            pending_tasks=data.get("pending_tasks") or data.get("待办事项") or data.get("pending_tasks_list"),
            notes=data.get("notes") or data.get("备注") or data.get("notes_text"),
        )

    def validate(self) -> List[str]:
        """
        验证必填字段

        Returns:
            错误信息列表，如果为空则表示验证通过
        """
        errors = []

        if not self.name:
            errors.append("患者姓名不能为空")
        if not self.bed:
            errors.append("床号不能为空")
        if not self.nursing_level:
            errors.append("护理级别不能为空")

        return errors

    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式

        Returns:
            字典格式的患者摘要
        """
        return {
            "patient_id": self.patient_id,
            "name": self.name,
            "bed": self.bed,
            "diagnosis": self.diagnosis,
            "special_orders": self.special_orders,
            "nursing_level": self.nursing_level,
            "vital_signs_summary": self.vital_signs_summary,
            "pending_tasks": self.pending_tasks,
            "notes": self.notes,
        }

    def __repr__(self) -> str:
        return (
            f"PatientSummary(name={self.name!r}, bed={self.bed!r}, "
            f"diagnosis={self.diagnosis!r}, nursing_level={self.nursing_level!r})"
        )


class ShiftRecord:
    """
    班次记录数据模型

    表示一次交班记录，包含当班所有患者的信息
    """

    def __init__(
        self,
        date: Optional[str] = None,
        shift_type: Optional[str] = None,
        department: Optional[str] = None,
        nurses: Optional[List[str]] = None,
        patients: Optional[List["PatientSummary"]] = None,
        general_notes: Optional[str] = None,
        shift_start: Optional[str] = None,
        shift_end: Optional[str] = None,
    ):
        self.date = date
        self.shift_type = shift_type
        self.department = department
        self.nurses = nurses or []
        self.patients = patients or []
        self.general_notes = general_notes
        self.shift_start = shift_start
        self.shift_end = shift_end

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ShiftRecord":
        """
        从字典构造 ShiftRecord 实例

        Args:
            data: 包含班次信息的字典

        Returns:
            ShiftRecord 实例
        """
        # 处理患者列表
        patients_data = data.get("patients") or data.get("患者列表") or []
        if isinstance(patients_data, list):
            patients = [
                p if isinstance(p, PatientSummary) else PatientSummary.from_dict(p)
                for p in patients_data
            ]
        else:
            patients = []

        return cls(
            date=data.get("date") or data.get("日期"),
            shift_type=data.get("shift_type") or data.get("班次") or data.get("shift"),
            department=data.get("department") or data.get("科室") or data.get("department_name"),
            nurses=data.get("nurses") or data.get("值班护士") or data.get("nurse_list"),
            patients=patients,
            general_notes=data.get("general_notes") or data.get("总体备注") or data.get("notes"),
            shift_start=data.get("shift_start") or data.get("班次开始时间"),
            shift_end=data.get("shift_end") or data.get("班次结束时间"),
        )

    def validate(self) -> List[str]:
        """
        验证必填字段

        Returns:
            错误信息列表，如果为空则表示验证通过
        """
        errors = []

        if not self.date:
            errors.append("日期不能为空")
        if not self.shift_type:
            errors.append("班次不能为空")
        if not self.department:
            errors.append("科室不能为空")

        # 验证每个患者
        for i, patient in enumerate(self.patients):
            patient_errors = patient.validate()
            for err in patient_errors:
                errors.append(f"患者 {i + 1} ({patient.name or '未知'}): {err}")

        return errors

    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式

        Returns:
            字典格式的班次记录
        """
        return {
            "date": self.date,
            "shift_type": self.shift_type,
            "department": self.department,
            "nurses": self.nurses,
            "patients": [p.to_dict() if isinstance(p, PatientSummary) else p for p in self.patients],
            "general_notes": self.general_notes,
            "shift_start": self.shift_start,
            "shift_end": self.shift_end,
        }

    def get_patient_count(self) -> int:
        """获取患者数量"""
        return len(self.patients)

    def get_critical_patients(self) -> List["PatientSummary"]:
        """
        获取需要重点关注的患者

        护理级别为"病危"或"病重"的患者视为重点患者

        Returns:
            需要重点关注的患者列表
        """
        critical_keywords = ["病危", "病重", "危重", "特级"]
        critical = []

        for patient in self.patients:
            if patient.nursing_level and any(kw in patient.nursing_level for kw in critical_keywords):
                critical.append(patient)

        return critical

    def __repr__(self) -> str:
        return (
            f"ShiftRecord(date={self.date!r}, shift_type={self.shift_type!r}, "
            f"department={self.department!r}, patients_count={len(self.patients)})"
        )


def create_shift_record_from_raw_data(
    raw_data: List[Dict[str, Any]],
    date: str,
    shift_type: str,
    department: str = "内科",
    nurses: Optional[List[str]] = None,
    shift_start: Optional[str] = None,
    shift_end: Optional[str] = None,
) -> ShiftRecord:
    """
    从原始数据（加载的护理记录）创建 ShiftRecord

    将每条原始记录转换为 PatientSummary，然后组装成 ShiftRecord

    Args:
        raw_data: 原始护理记录列表（从 Excel/CSV 加载的数据）
        date: 交班日期
        shift_type: 班次类型（morning/afternoon/night）
        department: 科室名称
        nurses: 值班护士列表
        shift_start: 班次开始时间（可选，用于自定义时间范围）
        shift_end: 班次结束时间（可选，用于自定义时间范围）

    Returns:
        ShiftRecord 实例
    """
    patients = [PatientSummary.from_dict(record) for record in raw_data]

    return ShiftRecord(
        date=date,
        shift_type=shift_type,
        department=department,
        nurses=nurses or [],
        patients=patients,
        shift_start=shift_start,
        shift_end=shift_end,
    )
