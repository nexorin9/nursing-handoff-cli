"""摘要生成核心引擎 - 纯规则引擎，无需LLM主路径，避免幻觉风险"""

import re
from datetime import datetime
from typing import Any, Dict, List, Optional

from jinja2 import Environment, FileSystemLoader, TemplateNotFound

from .models import PatientSummary, ShiftRecord


class SummaryEngineError(Exception):
    """摘要引擎相关错误的基类"""
    pass


class TemplateRenderError(SummaryEngineError):
    """模板渲染错误"""
    pass


class VitalSignsExtractor:
    """生命体征提取器"""

    # 异常值阈值
    ABNORMAL_TEMPERATURE_HIGH = 37.5  # 摄氏度
    ABNORMAL_TEMPERATURE_LOW = 36.0
    ABNORMAL_PULSE_HIGH = 100  # 次/分
    ABNORMAL_PULSE_LOW = 60
    ABNORMAL_BP_SYSTOLIC_HIGH = 140  # mmHg
    ABNORMAL_BP_DIASTOLIC_HIGH = 90
    ABNORMAL_BP_SYSTOLIC_LOW = 90
    ABNORMAL_BP_DIASTOLIC_LOW = 60
    ABNORMAL_SPO2_LOW = 95  # %

    @classmethod
    def extract_temperature(cls, records: List[Dict[str, Any]]) -> Optional[str]:
        """
        从记录中提取最新体温

        Args:
            records: 原始记录列表

        Returns:
            体温字符串，如 "36.8℃" 或 None
        """
        temps = []
        for record in records:
            temp = record.get("temperature") or record.get("体温") or record.get("temp")
            if temp is not None and temp != "":
                try:
                    val = float(str(temp).replace("℃", "").replace("C", ""))
                    temps.append((val, temp))
                except (ValueError, AttributeError):
                    pass

        if not temps:
            return None

        # 返回最新的体温
        return temps[-1][1]

    @classmethod
    def extract_pulse(cls, records: List[Dict[str, Any]]) -> Optional[str]:
        """从记录中提取最新脉搏"""
        pulses = []
        for record in records:
            pulse = record.get("pulse") or record.get("脉搏") or record.get("heart_rate")
            if pulse is not None and pulse != "":
                try:
                    val = int(str(pulse).split("/")[0])
                    pulses.append((val, pulse))
                except (ValueError, AttributeError):
                    pass

        if not pulses:
            return None
        return pulses[-1][1]

    @classmethod
    def extract_blood_pressure(cls, records: List[Dict[str, Any]]) -> Optional[str]:
        """从记录中提取最新血压"""
        bps = []
        for record in records:
            bp = record.get("blood_pressure") or record.get("血压") or record.get("bp")
            if bp is not None and bp != "":
                bps.append(bp)

        if not bps:
            return None
        return bps[-1]

    @classmethod
    def extract_spo2(cls, records: List[Dict[str, Any]]) -> Optional[str]:
        """从记录中提取最新血氧饱和度"""
        spo2_values = []
        for record in records:
            spo2 = record.get("spo2") or record.get("血氧饱和度") or record.get("oxygen_saturation")
            if spo2 is not None and spo2 != "":
                spo2_values.append(spo2)

        if not spo2_values:
            return None
        return spo2_values[-1]

    @classmethod
    def is_abnormal_temperature(cls, temp_str: Optional[str]) -> bool:
        """判断体温是否异常"""
        if not temp_str:
            return False
        try:
            val = float(str(temp_str).replace("℃", "").replace("C", ""))
            return val > cls.ABNORMAL_TEMPERATURE_HIGH or val < cls.ABNORMAL_TEMPERATURE_LOW
        except (ValueError, AttributeError):
            return False

    @classmethod
    def is_abnormal_pulse(cls, pulse_str: Optional[str]) -> bool:
        """判断脉搏是否异常"""
        if not pulse_str:
            return False
        try:
            val = int(str(pulse_str).split("/")[0])
            return val > cls.ABNORMAL_PULSE_HIGH or val < cls.ABNORMAL_PULSE_LOW
        except (ValueError, AttributeError):
            return False

    @classmethod
    def is_abnormal_blood_pressure(cls, bp_str: Optional[str]) -> bool:
        """判断血压是否异常"""
        if not bp_str:
            return False
        match = re.match(r"(\d+)/(\d+)", str(bp_str))
        if not match:
            return False
        systolic, diastolic = int(match.group(1)), int(match.group(2))
        return (
            systolic > cls.ABNORMAL_BP_SYSTOLIC_HIGH
            or systolic < cls.ABNORMAL_BP_SYSTOLIC_LOW
            or diastolic > cls.ABNORMAL_BP_DIASTOLIC_HIGH
            or diastolic < cls.ABNORMAL_BP_DIASTOLIC_LOW
        )

    @classmethod
    def is_abnormal_spo2(cls, spo2_str: Optional[str]) -> bool:
        """判断血氧是否异常"""
        if not spo2_str:
            return False
        try:
            val = int(str(spo2_str).replace("%", ""))
            return val < cls.ABNORMAL_SPO2_LOW
        except (ValueError, AttributeError):
            return False


def extract_vital_signs_summary(records: List[Dict[str, Any]]) -> str:
    """
    合并多条生命体征记录，提取最新值和异常值

    纯规则引擎实现，无需LLM。

    Args:
        records: 原始护理记录列表

    Returns:
        生命体征摘要字符串
    """
    if not records:
        return "--"

    parts = []

    # 提取各项生命体征
    temp = VitalSignsExtractor.extract_temperature(records)
    pulse = VitalSignsExtractor.extract_pulse(records)
    bp = VitalSignsExtractor.extract_blood_pressure(records)
    spo2 = VitalSignsExtractor.extract_spo2(records)

    # 构建摘要
    if temp:
        abnormal_marker = " ⚠️异常" if VitalSignsExtractor.is_abnormal_temperature(temp) else ""
        parts.append(f"体温{temp}{abnormal_marker}")

    if pulse:
        abnormal_marker = " ⚠️异常" if VitalSignsExtractor.is_abnormal_pulse(pulse) else ""
        parts.append(f"脉搏{pulse}次/分{abnormal_marker}")

    if bp:
        abnormal_marker = " ⚠️异常" if VitalSignsExtractor.is_abnormal_blood_pressure(bp) else ""
        parts.append(f"血压{bp}mmHg{abnormal_marker}")

    if spo2:
        abnormal_marker = " ⚠️异常" if VitalSignsExtractor.is_abnormal_spo2(spo2) else ""
        parts.append(f"血氧{spo2}%{abnormal_marker}")

    if not parts:
        # 如果没有明确的生命体征字段，尝试从 nursing_notes 推断
        notes = []
        for record in records:
            nursing_note = record.get("nursing_notes") or record.get("护理记录") or record.get("护理措施")
            if nursing_note and str(nursing_note).strip():
                notes.append(str(nursing_note).strip())

        if notes:
            return notes[-1][:100] + ("..." if len(notes[-1]) > 100 else "")
        return "--"

    return "，".join(parts)


def extract_special_orders(records: List[Dict[str, Any]]) -> List[str]:
    """
    从医嘱字段提取特殊护理命令

    Args:
        records: 原始护理记录列表

    Returns:
        特殊医嘱列表
    """
    orders_set = set()

    for record in records:
        # 尝试多个可能的字段名
        orders = (
            record.get("special_orders")
            or record.get("特殊医嘱")
            or record.get("special_orders_list")
            or record.get("特殊护理")
            or record.get("treatment")
            or record.get("处理措施")
        )

        if not orders:
            continue

        # 如果是字符串，按分隔符分割
        if isinstance(orders, str):
            # 按常见分隔符分割
            for sep in ["，", ",", "、", ";", "；", "|"]:
                if sep in orders:
                    for order in orders.split(sep):
                        order = order.strip()
                        if order and order not in ["无", "无特殊", "无特殊医嘱", "None", ""]:
                            orders_set.add(order)
                    break
            else:
                # 没有分隔符，整个作为一个医嘱
                orders = orders.strip()
                if orders and orders not in ["无", "无特殊", "无特殊医嘱", "None"]:
                    orders_set.add(orders)
        elif isinstance(orders, list):
            for order in orders:
                if order and str(order).strip() not in ["无", "无特殊", "None"]:
                    orders_set.add(str(order).strip())

    return list(orders_set)


def extract_pending_tasks(records: List[Dict[str, Any]]) -> List[str]:
    """
    从护理记录提取待执行事项

    Args:
        records: 原始护理记录列表

    Returns:
        待办事项列表
    """
    tasks_set = set()

    for record in records:
        # 尝试多个可能的字段名
        tasks = (
            record.get("pending_tasks")
            or record.get("待办事项")
            or record.get("待执行")
            or record.get("todo")
            or record.get("pending_tasks_list")
        )

        if not tasks:
            continue

        # 如果是字符串，按分隔符分割
        if isinstance(tasks, str):
            for sep in ["，", ",", "、", ";", "；", "|"]:
                if sep in tasks:
                    for task in tasks.split(sep):
                        task = task.strip()
                        if task and task not in ["无", "无待办", "无", "None", ""]:
                            tasks_set.add(task)
                    break
            else:
                tasks = tasks.strip()
                if tasks and tasks not in ["无", "无待办", "None"]:
                    tasks_set.add(tasks)
        elif isinstance(tasks, list):
            for task in tasks:
                if task and str(task).strip() not in ["无", "无待办", "None"]:
                    tasks_set.add(str(task).strip())

    return list(tasks_set)


def detect_critical_patients(patients: List[PatientSummary]) -> List[PatientSummary]:
    """
    识别需要重点交接的患者

    包括：病危/病重/危重/特级护理、新入、手术、苏醒等

    Args:
        patients: 患者摘要列表

    Returns:
        需要重点关注的患者列表
    """
    critical_keywords = [
        "病危", "病重", "危重", "特级", "抢救",
        "新入", "新入院", "新入", "手术", "术后",
        "苏醒", "转出", "转入", "ICU", "CCU",
        "心电监护", "呼吸机", "IABP", "CRRT", "透析"
    ]

    critical_patients = []

    for patient in patients:
        is_critical = False

        # 检查护理级别
        if patient.nursing_level:
            nl = patient.nursing_level
            if any(kw in nl for kw in ["病危", "病重", "危重", "特级", "抢救"]):
                is_critical = True

        # 检查诊断
        if patient.diagnosis:
            diag = patient.diagnosis
            if any(kw in diag for kw in ["心梗", "脑梗", "大出血", "休克", "昏迷"]):
                is_critical = True

        # 检查特殊医嘱
        if patient.special_orders:
            for order in patient.special_orders:
                order_lower = str(order).lower()
                if any(kw in order_lower for kw in ["监护", "抢救", "呼吸机", "透析", "IABP"]):
                    is_critical = True
                    break

        # 检查待办事项中的紧急任务
        if patient.pending_tasks:
            for task in patient.pending_tasks:
                task_lower = str(task).lower()
                if any(kw in task_lower for kw in ["急", "立即", "马上", "尽快"]):
                    is_critical = True
                    break

        # 检查备注中的特殊情况
        if patient.notes:
            notes_lower = str(patient.notes).lower()
            if any(kw in notes_lower for kw in ["病情变化", "恶化", "抢救", "紧急"]):
                is_critical = True

        if is_critical:
            critical_patients.append(patient)

    return critical_patients


def get_critical_patient_names(patients: List[PatientSummary]) -> List[str]:
    """
    获取需要重点关注患者的床号和姓名列表

    Args:
        patients: 患者摘要列表

    Returns:
        重点患者信息字符串列表
    """
    critical = detect_critical_patients(patients)
    return [f"{p.bed or '--'} {p.name or '--'}" for p in critical]


def generate_patient_summary_from_records(
    records: List[Dict[str, Any]]
) -> PatientSummary:
    """
    从原始记录列表生成患者摘要

    Args:
        records: 该患者的多条原始护理记录

    Returns:
        PatientSummary 实例
    """
    if not records:
        return PatientSummary()

    # 取第一条记录的基本信息
    first_record = records[0]

    # 从所有记录中提取完整信息
    patient_id = (
        first_record.get("patient_id")
        or first_record.get("患者ID")
        or first_record.get("patientid")
        or first_record.get("住院号")
    )

    name = (
        first_record.get("patient_name")
        or first_record.get("name")
        or first_record.get("患者姓名")
        or first_record.get("姓名")
    )

    bed = (
        first_record.get("bed")
        or first_record.get("bed_number")
        or first_record.get("床号")
        or first_record.get("床位号")
    )

    diagnosis = (
        first_record.get("diagnosis")
        or first_record.get("diagnosis_name")
        or first_record.get("诊断")
        or first_record.get("入院诊断")
    )

    nursing_level = (
        first_record.get("nursing_level")
        or first_record.get("护理级别")
        or first_record.get("care_level")
    )

    notes = (
        first_record.get("notes")
        or first_record.get("备注")
        or first_record.get("remark")
    )

    # 从所有记录中提取生命体征、特殊医嘱、待办事项
    vital_signs_summary = extract_vital_signs_summary(records)
    special_orders = extract_special_orders(records)
    pending_tasks = extract_pending_tasks(records)

    return PatientSummary(
        patient_id=patient_id,
        name=name,
        bed=bed,
        diagnosis=diagnosis,
        special_orders=special_orders if special_orders else None,
        nursing_level=nursing_level,
        vital_signs_summary=vital_signs_summary,
        pending_tasks=pending_tasks if pending_tasks else None,
        notes=notes,
    )


def group_records_by_patient(
    records: List[Dict[str, Any]]
) -> Dict[str, List[Dict[str, Any]]]:
    """
    将记录按患者分组

    Args:
        records: 所有原始护理记录

    Returns:
        以患者标识（床号+姓名）为键的记录分组字典
    """
    groups: Dict[str, List[Dict[str, Any]]] = {}

    for record in records:
        # 使用床号和姓名作为患者标识
        bed = str(record.get("bed") or record.get("床号") or "")
        name = str(record.get("patient_name") or record.get("name") or record.get("患者姓名") or record.get("姓名") or "")
        key = f"{bed}_{name}"

        if key not in groups:
            groups[key] = []

        # 合并同一条记录中的列表字段
        merged_record = dict(record)
        for k, v in record.items():
            if isinstance(v, str):
                # 检查是否包含多值分隔符
                for sep in ["，", ",", "、", ";", "；"]:
                    if sep in v:
                        merged_record[k] = [item.strip() for item in v.split(sep) if item.strip()]
                        break

        groups[key].append(merged_record)

    return groups


def _find_template_dir() -> str:
    """
    查找模板目录，支持两种运行模式：
    1. 作为已安装包运行（__file__ 在 site-packages 下）
    2. 作为源码运行（python -m 从项目根目录，__file__ 在 src 下）
    """
    from pathlib import Path
    import os

    # 方法1：从 __file__ 向上查找 templates 目录
    current = Path(__file__).resolve()
    for parent in current.parents:
        template_candidate = parent / "templates"
        if template_candidate.is_dir():
            return str(template_candidate)

    # 方法2：查找项目根目录（向上查找包含 pyproject.toml 的目录）
    current = Path(__file__).resolve()
    for parent in current.parents:
        if (parent / "pyproject.toml").exists():
            template_candidate = parent / "templates"
            if template_candidate.is_dir():
                return str(template_candidate)

    # 方法3：使用当前工作目录（适用于 python -m 直接运行）
    cwd = Path.cwd()
    template_candidate = cwd / "templates"
    if template_candidate.is_dir():
        return str(template_candidate)

    # 方法4：使用环境变量或默认路径
    env_template_dir = os.environ.get("NURSING_HANDOFF_TEMPLATE_DIR")
    if env_template_dir and Path(env_template_dir).is_dir():
        return env_template_dir

    # 回退到相对于 __file__ 的路径
    return str(Path(__file__).parent.parent.parent / "templates")


def generate_shift_summary(
    shift_record: ShiftRecord,
    template_name: str = "plain",
    template_dir: Optional[str] = None
) -> str:
    """
    使用 Jinja2 模板生成交班摘要

    Args:
        shift_record: 班次记录
        template_name: 模板名称（plain/print/md）
        template_dir: 模板目录路径，默认使用内置模板

    Returns:
        渲染后的摘要字符串

    Raises:
        TemplateRenderError: 模板渲染失败
    """
    try:
        if template_dir is None:
            # 使用项目内置模板目录
            template_dir = _find_template_dir()

        env = Environment(loader=FileSystemLoader(template_dir))

        # 添加自定义过滤器
        def default_filter(value, default="--"):
            """当值为 None 或空时返回默认值"""
            if value is None or value == "":
                return default
            return value

        env.filters["default"] = default_filter

        # 选择模板
        template_map = {
            "plain": "shift_summary.txt.j2",
            "print": "shift_summary_print.txt.j2",
            "md": "shift_summary.md.j2",
        }

        jinja_template = template_map.get(template_name, "shift_summary.txt.j2")

        template = env.get_template(jinja_template)

        # 添加生成时间
        context = {
            "shift_record": shift_record,
            "generate_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

        return template.render(**context)

    except TemplateNotFound:
        raise TemplateRenderError(
            f"模板文件不存在: {template_name}\n"
            f"提示: 可用的模板有 plain、print、md"
        )
    except Exception as e:
        raise TemplateRenderError(
            f"模板渲染失败: {e}\n"
            f"提示: 请检查模板语法是否正确"
        )


def generate_json_summary(shift_record: ShiftRecord) -> Dict[str, Any]:
    """
    生成结构化 JSON 摘要（供其他系统集成）

    Args:
        shift_record: 班次记录

    Returns:
        包含班次信息、患者列表等结构化数据的字典
    """
    from datetime import datetime

    # 班次名称映射
    shift_name_map = {
        "morning": "上午班",
        "afternoon": "下午班",
        "night": "夜班",
    }

    # 构建 JSON 结构
    json_data = {
        "version": "1.0",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "shift_info": {
            "date": shift_record.date or "",
            "shift_type": shift_record.shift_type or "",
            "shift_name": shift_name_map.get(shift_record.shift_type or "", shift_record.shift_type or ""),
            "department": shift_record.department or "",
            "nurses": shift_record.nurses or [],
            "shift_start": shift_record.shift_start or "",
            "shift_end": shift_record.shift_end or "",
            "patient_count": len(shift_record.patients) if shift_record.patients else 0,
            "general_notes": shift_record.general_notes or "",
        },
        "patients": [],
    }

    # 添加患者列表
    if shift_record.patients:
        for i, patient in enumerate(shift_record.patients, 1):
            patient_dict = {
                "index": i,
                "patient_id": patient.patient_id or "",
                "name": patient.name or "",
                "bed": patient.bed or "",
                "diagnosis": patient.diagnosis or "",
                "nursing_level": patient.nursing_level or "",
                "vital_signs_summary": patient.vital_signs_summary or "",
                "special_orders": patient.special_orders or [],
                "pending_tasks": patient.pending_tasks or [],
                "notes": patient.notes or "",
            }
            json_data["patients"].append(patient_dict)

    return json_data


def generate_shift_summary_with_auto_detect(
    records: List[Dict[str, Any]],
    date: str,
    shift_type: str,
    department: str = "内科",
    nurses: Optional[List[str]] = None,
    template_name: str = "plain",
    shift_start: Optional[str] = None,
    shift_end: Optional[str] = None,
) -> str:
    """
    自动从原始记录生成交班摘要的便捷函数

    Args:
        records: 原始护理记录列表
        date: 交班日期
        shift_type: 班次类型（morning/afternoon/night）
        department: 科室名称
        nurses: 值班护士列表
        template_name: 模板名称
        shift_start: 班次开始时间（可选，用于自定义时间范围）
        shift_end: 班次结束时间（可选，用于自定义时间范围）

    Returns:
        渲染后的摘要字符串
    """
    # 按患者分组
    patient_groups = group_records_by_patient(records)

    # 为每个患者生成摘要
    patients = []
    for group_key, group_records in patient_groups.items():
        patient_summary = generate_patient_summary_from_records(group_records)
        patients.append(patient_summary)

    # 创建班次记录
    shift_record = ShiftRecord(
        date=date,
        shift_type=shift_type,
        department=department,
        nurses=nurses or [],
        patients=patients,
        shift_start=shift_start,
        shift_end=shift_end,
    )

    # 生成摘要
    return generate_shift_summary(shift_record, template_name)
