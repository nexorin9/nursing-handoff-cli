"""护理交接班摘要 CLI 主入口"""

from datetime import date as DateClass
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.traceback import install as install_traceback
from rich.logging import RichHandler
import logging

from nursing_handoff_cli import __version__
from .config_loader import (
    load_config,
    get_template_config,
    get_template_for_department,
    get_default_department,
    list_departments,
    DepartmentNotFoundError,
)
from .data_loader import load_nursing_records
from .field_mapper import FieldMapper
from .summary_engine import generate_shift_summary_with_auto_detect
from .exceptions import NursingHandoffError, EmptyDataError, DataLoaderError
from jinja2 import Environment, FileSystemLoader, TemplateNotFound
from pathlib import Path as PathHelper

# 先创建 Console 实例
console = Console()

# 安装 Rich traceback 处理器，替换默认异常输出（在 Console 创建之后）
install_traceback(console=console, show_locals=False, suppress=[typer])

# 配置 Rich 日志处理器（使用相同的 console 实例）
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[RichHandler(console=console, rich_tracebacks=True, show_time=True, show_path=False)]
)

logger = logging.getLogger("nursing_handoff")


def handle_nursing_handoff_error(e: NursingHandoffError) -> None:
    """
    统一处理 NursingHandoffError 异常，显示用户友好的错误信息

    Args:
        e: NursingHandoffError 实例
    """
    console.print(Panel(
        f"[bold red]错误[/bold red]\n\n"
        f"[red]{e.message}[/red]",
        title="操作失败",
        border_style="red"
    ))
    if e.hint:
        console.print(f"[dim]{e.hint}[/dim]")


app = typer.Typer(
    name="nursing-handoff",
    help="护理交接班摘要CLI工具 - 读取护理记录，生成结构化交班摘要",
    add_completion=False,
)


# 全局版本选项
version_option: Optional[bool] = typer.Option(
    None,
    "--version",
    help="显示版本号",
    is_eager=True,
)


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: Optional[bool] = version_option,
):
    """护理交接班摘要CLI工具"""
    if version:
        console.print(f"[bold cyan]nursing-handoff CLI[/bold cyan] [green]v{__version__}[/green]")
        raise typer.Exit()
    if ctx.invoked_subcommand is None:
        console.print(Panel.fit(
            f"[bold cyan]护理交接班摘要CLI工具[/bold cyan]\n"
            f"版本: v{__version__}\n"
            f"[dim]使用 --help 查看可用命令[/dim]",
            border_style="cyan"
        ))


@app.command()
def info():
    """显示程序信息"""
    info_table = Table(title="程序信息", show_header=False, border_style="cyan")
    info_table.add_column("项目", style="cyan", width=20)
    info_table.add_column("详情", style="green")

    info_table.add_row("工具名称", "护理交接班摘要CLI工具")
    info_table.add_row("版本", f"v{__version__}")
    info_table.add_row("用途", "读取护理记录Excel/CSV文件，生成交班摘要")
    info_table.add_row("支持格式", "Excel (.xlsx, .xls), CSV")

    console.print(info_table)


@app.command()
def generate(
    file: str = typer.Argument(..., help="护理记录文件路径（支持 .xlsx, .xls, .csv）"),
    date: Optional[str] = typer.Option(None, "--date", "-d", help="交班日期（格式：YYYY-MM-DD，默认今日）"),
    shift: str = typer.Option("morning", "--shift", "-s", help="班次类型：morning/afternoon/night"),
    shift_start: Optional[str] = typer.Option(None, "--shift-start", help="班次开始时间（格式：HH:MM，例如 08:00）"),
    shift_end: Optional[str] = typer.Option(None, "--shift-end", help="班次结束时间（格式：HH:MM，例如 16:00）"),
    template: str = typer.Option("plain", "--template", "-t", help="输出模板：plain/print/md"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="输出文件路径（默认输出到标准输出）"),
    department: str = typer.Option("内科", "--department", help="科室名称"),
    config_path: Optional[str] = typer.Option(None, "--config", help="配置文件路径"),
):
    """
    生成护理交班摘要

    从 Excel/CSV 文件读取护理记录，按结构化模板生成交班摘要。
    """
    # 参数验证
    if shift not in ["morning", "afternoon", "night"]:
        console.print(f"[red]错误：无效的班次类型 '{shift}'[/red]")
        console.print("可选值：morning, afternoon, night")
        raise typer.Exit(code=1)

    if template not in ["plain", "print", "md"]:
        console.print(f"[red]错误：无效的模板类型 '{template}'[/red]")
        console.print("可选值：plain, print, md")
        raise typer.Exit(code=1)

    # 默认日期为今天
    if date is None:
        date = DateClass.today().strftime("%Y-%m-%d")

    # 检查文件是否存在
    file_path = Path(file)
    if not file_path.exists():
        console.print(f"[red]错误：文件不存在: {file}[/red]")
        raise typer.Exit(code=1)

    try:
        # 显示标题
        console.print(Panel.fit(
            f"[bold cyan]护理交班摘要生成[/bold cyan]\n"
            f"文件：{file}\n"
            f"日期：{date} | 班次：{shift} | 模板：{template}\n"
            f"科室：{department}",
            border_style="cyan"
        ))

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
        ) as progress:
            # 步骤1：加载配置（根据科室确定使用的模板）
            task_config = progress.add_task("[cyan]加载配置...", total=None)
            try:
                config = load_config(config_path)
                # 根据科室获取对应的模板名称
                try:
                    template_name = get_template_for_department(config, department)
                except DepartmentNotFoundError:
                    # 科室不在配置中，使用 standard 模板
                    console.print(f"[yellow]警告：科室 '{department}' 未在配置中定义，使用标准模板[/yellow]")
                    template_name = "standard"

                # 验证模板存在
                get_template_config(config, template_name)
                progress.update(task_config, completed=True)

                # 创建字段映射器（使用科室对应的模板）
                field_mapper = FieldMapper()
                field_mapper.load_mapping(config, template_name)
            except Exception as e:
                progress.update(task_config, completed=True)
                console.print(f"[yellow]配置加载跳过（将使用默认字段名）：{e}[/yellow]")
                config = {}
                field_mapper = None

            # 步骤2：读取数据
            task_read = progress.add_task("[cyan]读取护理记录...", total=None)
            try:
                records = load_nursing_records(file)
                progress.update(task_read, completed=True)

                if not records:
                    progress.update(task_read, completed=True)
                    raise EmptyDataError(
                        file_path=file,
                        hint="请检查文件内容是否包含有效的表头和数据行"
                    )

                console.print(f"[green]✓ 已读取 {len(records)} 条护理记录[/green]")
            except DataLoaderError as e:
                progress.update(task_read, completed=True)
                console.print("[red]错误：读取文件失败[/red]")
                console.print(f"[red]{e}[/red]")
                raise typer.Exit(code=1)

            # 步骤3：字段映射（如果配置可用）
            if field_mapper and field_mapper.has_mapping():
                task_map = progress.add_task("[cyan]字段映射...", total=None)
                mapped_records = []
                for raw_record in records:
                    if field_mapper:
                        mapped_record = field_mapper.map_row(raw_record)
                    else:
                        mapped_record = raw_record
                    mapped_records.append(mapped_record)
                progress.update(task_map, completed=True)
                records = mapped_records

            # 步骤4：生成摘要
            task_gen = progress.add_task("[cyan]生成交班摘要...", total=None)
            try:
                summary = generate_shift_summary_with_auto_detect(
                    records=records,
                    date=date,
                    shift_type=shift,
                    department=department,
                    template_name=template,
                    shift_start=shift_start,
                    shift_end=shift_end,
                )
                progress.update(task_gen, completed=True)
            except Exception as e:
                progress.update(task_gen, completed=True)
                console.print("[red]错误：生成摘要失败[/red]")
                console.print(f"[red]{e}[/red]")
                raise typer.Exit(code=1)

        # 步骤5：输出结果
        console.print("\n[bold green]✓ 摘要生成成功！[/bold green]\n")

        if output:
            # 输出到文件
            output_path = Path(output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(summary)
            console.print(f"[green]✓ 已保存到：{output}[/green]")
        else:
            # 输出到标准输出
            console.print(summary)

    except KeyboardInterrupt:
        console.print("\n[yellow]已取消操作[/yellow]")
        raise typer.Exit(code=130)


@app.command()
def export(
    file: str = typer.Argument(..., help="护理记录文件路径（支持 .xlsx, .xls, .csv）"),
    date: Optional[str] = typer.Option(None, "--date", "-d", help="交班日期（格式：YYYY-MM-DD，默认今日）"),
    shift: str = typer.Option("morning", "--shift", "-s", help="班次类型：morning/afternoon/night（支持多班次，用逗号分隔，如 morning,afternoon）"),
    shift_start: Optional[str] = typer.Option(None, "--shift-start", help="班次开始时间（格式：HH:MM，例如 08:00）"),
    shift_end: Optional[str] = typer.Option(None, "--shift-end", help="班次结束时间（格式：HH:MM，例如 16:00）"),
    template: str = typer.Option("plain", "--template", "-t", help="输出模板：plain/print/md"),
    format: str = typer.Option("txt", "--format", "-f", help="导出格式：txt/html/json（逗号分隔，如 txt,html,json）"),
    output_dir: Optional[str] = typer.Option(None, "--output-dir", "-o", help="输出目录（默认当前目录）"),
    department: str = typer.Option("内科", "--department", help="科室名称"),
    config_path: Optional[str] = typer.Option(None, "--config", help="配置文件路径"),
):
    """
    导出护理交班摘要为多种格式

    支持导出为 txt、html 和 json 格式，支持批量导出（同一日期多个班次）。
    """
    # 参数验证
    valid_shifts = ["morning", "afternoon", "night"]
    shifts = [s.strip() for s in shift.split(",")]
    for s in shifts:
        if s not in valid_shifts:
            console.print(f"[red]错误：无效的班次类型 '{s}'[/red]")
            console.print("可选值：morning, afternoon, night")
            raise typer.Exit(code=1)

    valid_formats = ["txt", "html", "json"]
    formats = [fmt.strip() for fmt in format.split(",")]
    for fmt in formats:
        if fmt not in valid_formats:
            console.print(f"[red]错误：无效的格式 '{fmt}'[/red]")
            console.print("可选值：txt, html, json")
            raise typer.Exit(code=1)

    if template not in ["plain", "print", "md"]:
        console.print(f"[red]错误：无效的模板类型 '{template}'[/red]")
        console.print("可选值：plain, print, md")
        raise typer.Exit(code=1)

    # 默认日期为今天
    if date is None:
        date = DateClass.today().strftime("%Y-%m-%d")

    # 检查文件是否存在
    file_path = Path(file)
    if not file_path.exists():
        console.print(f"[red]错误：文件不存在: {file}[/red]")
        raise typer.Exit(code=1)

    # 设置输出目录
    if output_dir:
        out_dir = Path(output_dir)
    else:
        out_dir = Path.cwd()
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        # 显示标题
        console.print(Panel.fit(
            f"[bold cyan]护理交班摘要导出[/bold cyan]\n"
            f"文件：{file}\n"
            f"日期：{date} | 班次：{shift} | 模板：{template}\n"
            f"格式：{format} | 输出目录：{out_dir}",
            border_style="cyan"
        ))

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
        ) as progress:
            # 步骤1：加载配置（根据科室确定使用的模板）
            task_config = progress.add_task("[cyan]加载配置...", total=None)
            try:
                config = load_config(config_path)
                # 根据科室获取对应的模板名称
                try:
                    template_name = get_template_for_department(config, department)
                except DepartmentNotFoundError:
                    console.print(f"[yellow]警告：科室 '{department}' 未在配置中定义，使用标准模板[/yellow]")
                    template_name = "standard"

                # 验证模板存在
                get_template_config(config, template_name)
                progress.update(task_config, completed=True)

                field_mapper = FieldMapper()
                field_mapper.load_mapping(config, template_name)
            except Exception as e:
                progress.update(task_config, completed=True)
                console.print(f"[yellow]配置加载跳过（将使用默认字段名）：{e}[/yellow]")
                config = {}
                field_mapper = None

            # 步骤2：读取数据
            task_read = progress.add_task("[cyan]读取护理记录...", total=None)
            try:
                records = load_nursing_records(file)
                progress.update(task_read, completed=True)

                if not records:
                    progress.update(task_read, completed=True)
                    raise EmptyDataError(
                        file_path=file,
                        hint="请检查文件内容是否包含有效的表头和数据行"
                    )

                console.print(f"[green]✓ 已读取 {len(records)} 条护理记录[/green]")
            except DataLoaderError as e:
                progress.update(task_read, completed=True)
                console.print("[red]错误：读取文件失败[/red]")
                console.print(f"[red]{e}[/red]")
                raise typer.Exit(code=1)

            # 步骤3：字段映射（如果配置可用）
            if field_mapper and field_mapper.has_mapping():
                task_map = progress.add_task("[cyan]字段映射...", total=None)
                mapped_records = []
                for raw_record in records:
                    if field_mapper:
                        mapped_record = field_mapper.map_row(raw_record)
                    else:
                        mapped_record = raw_record
                    mapped_records.append(mapped_record)
                progress.update(task_map, completed=True)
                records = mapped_records

            # 步骤4：批量生成并导出各班次摘要
            total_tasks = len(shifts) * len(formats)
            task_export = progress.add_task("[cyan]导出摘要...", total=total_tasks)

            exported_files = []

            for shift_item in shifts:
                # 生成该班次的摘要
                try:
                    summary_data = generate_shift_summary_with_auto_detect(
                        records=records,
                        date=date,
                        shift_type=shift_item,
                        department=department,
                        template_name=template,
                        shift_start=shift_start,
                        shift_end=shift_end,
                    )
                except Exception as e:
                    console.print(f"[red]错误：生成 {shift_item} 班次摘要失败[/red]")
                    console.print(f"[red]{e}[/red]")
                    continue

                # 获取 ShiftRecord 对象用于模板渲染
                from .models import create_shift_record_from_raw_data
                shift_record = create_shift_record_from_raw_data(
                    raw_data=records,
                    date=date,
                    shift_type=shift_item,
                    department=department,
                    shift_start=shift_start,
                    shift_end=shift_end,
                )

                # 导出各格式
                for fmt in formats:
                    progress.update(task_export, advance=1)

                    if fmt == "txt":
                        # txt 格式：直接使用已生成的 summary
                        filename = f"shift_summary_{date}_{shift_item}.txt"
                        output_path = out_dir / filename
                        with open(output_path, "w", encoding="utf-8") as f:
                            f.write(summary_data)
                        exported_files.append(str(output_path))

                    elif fmt == "html":
                        # html 格式：使用 Jinja2 渲染 HTML 模板
                        template_dir = PathHelper(__file__).parent.parent.parent / "templates"
                        try:
                            env = Environment(loader=FileSystemLoader(str(template_dir)))
                            html_template = env.get_template("shift_summary.html.j2")

                            # 为 HTML 渲染准备数据
                            from datetime import datetime
                            render_data = {
                                "shift_record": shift_record,
                                "generated_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            }
                            html_content = html_template.render(**render_data)

                            filename = f"shift_summary_{date}_{shift_item}.html"
                            output_path = out_dir / filename
                            with open(output_path, "w", encoding="utf-8") as f:
                                f.write(html_content)
                            exported_files.append(str(output_path))
                        except TemplateNotFound:
                            console.print("[yellow]警告：HTML 模板未找到，跳过 HTML 导出[/yellow]")
                        except Exception as e:
                            console.print(f"[yellow]警告：HTML 渲染失败：{e}[/yellow]")

                    elif fmt == "json":
                        # json 格式：生成结构化 JSON
                        from .summary_engine import generate_json_summary
                        import json

                        try:
                            json_data = generate_json_summary(shift_record)
                            json_content = json.dumps(json_data, ensure_ascii=False, indent=2)

                            filename = f"shift_summary_{date}_{shift_item}.json"
                            output_path = out_dir / filename
                            with open(output_path, "w", encoding="utf-8") as f:
                                f.write(json_content)
                            exported_files.append(str(output_path))
                        except Exception as e:
                            console.print(f"[yellow]警告：JSON 生成失败：{e}[/yellow]")

        # 显示导出结果
        console.print("\n[bold green]✓ 导出完成！[/bold green]\n")
        if exported_files:
            console.print("[bold]已导出的文件：[/bold]")
            for f in exported_files:
                console.print(f"  📄 {f}")
        else:
            console.print("[yellow]警告：没有文件被导出[/yellow]")

    except KeyboardInterrupt:
        console.print("\n[yellow]已取消操作[/yellow]")
        raise typer.Exit(code=130)


@app.command()
def config(
    action: str = typer.Argument(..., help="操作类型：show（显示配置）/ templates（列出模板）/ departments（列出科室）/ validate（验证语法）"),
    config_path: Optional[str] = typer.Option(None, "--config", "-c", help="配置文件路径（validate 操作时必填）"),
):
    """
    配置管理命令

    - show：显示当前加载的配置
    - templates：列出所有可用模板
    - departments：列出所有已配置的科室
    - validate：验证 YAML 配置文件语法
    """
    valid_actions = ["show", "templates", "departments", "validate"]
    if action not in valid_actions:
        console.print(f"[red]错误：无效的操作 '{action}'[/red]")
        console.print(f"可选值：{', '.join(valid_actions)}")
        raise typer.Exit(code=1)

    if action == "show":
        # 显示当前配置
        try:
            cfg = load_config(config_path)

            # 创建配置展示表格
            table = Table(title="当前配置", show_header=True, header_style="bold cyan")
            table.add_column("配置项", style="cyan", width=30)
            table.add_column("值", style="green")

            # 显示基本信息
            if "version" in cfg:
                table.add_row("版本", cfg["version"])
            if "description" in cfg:
                table.add_row("描述", cfg["description"])

            console.print(table)

            # 显示模板列表
            if "templates" in cfg:
                templates_table = Table(title="已加载的模板", show_header=True, header_style="bold cyan")
                templates_table.add_column("模板名", style="cyan", width=20)
                templates_table.add_column("名称", width=25)
                templates_table.add_column("适用科室", width=20)
                templates_table.add_column("字段数", justify="right", width=10)

                for template_name, template_data in cfg["templates"].items():
                    name = template_data.get("name", template_name)
                    dept = template_data.get("department", "-")
                    field_count = len(template_data.get("field_mappings", {}))
                    templates_table.add_row(template_name, name, dept, str(field_count))

                console.print(templates_table)

            # 显示导出配置
            if "export" in cfg:
                export_cfg = cfg["export"]
                export_table = Table(title="导出配置", show_header=True, header_style="bold cyan")
                export_table.add_column("配置项", style="cyan", width=30)
                export_table.add_column("值", style="green")

                if "default_template" in export_cfg:
                    export_table.add_row("默认模板", export_cfg["default_template"])

                console.print(export_table)

            console.print("\n[green]✓ 配置加载成功[/green]")

        except Exception as e:
            console.print("[red]错误：加载配置失败[/red]")
            console.print(f"[red]{e}[/red]")
            raise typer.Exit(code=1)

    elif action == "templates":
        # 列出所有可用模板
        try:
            cfg = load_config(config_path)

            if "templates" not in cfg:
                console.print("[yellow]警告：配置中没有模板定义[/yellow]")
                raise typer.Exit(code=0)

            templates_table = Table(
                title="可用模板列表",
                show_header=True,
                header_style="bold cyan",
                caption="使用 --template 参数指定模板"
            )
            templates_table.add_column("模板ID", style="cyan", width=15)
            templates_table.add_column("模板名称", width=20)
            templates_table.add_column("适用科室", width=15)
            templates_table.add_column("描述", style="dim")
            templates_table.add_column("字段数", justify="right", width=10)

            for template_name, template_data in cfg["templates"].items():
                name = template_data.get("name", template_name)
                dept = template_data.get("department", "-")
                desc = template_data.get("description", "-")
                field_count = len(template_data.get("field_mappings", {}))

                templates_table.add_row(
                    template_name,
                    f"[bold]{name}[/bold]",
                    dept,
                    desc,
                    str(field_count)
                )

            console.print(templates_table)

            # 显示每个模板的字段详情（可选）
            console.print("\n[bold cyan]字段映射详情：[/bold cyan]")

            for template_name, template_data in cfg["templates"].items():
                console.print(f"\n[bold]{template_name}[/bold] ({template_data.get('name', template_name)}):")

                if "field_mappings" in template_data:
                    # 显示前10个字段作为示例
                    fields = list(template_data["field_mappings"].keys())[:10]
                    for field in fields:
                        aliases = template_data["field_mappings"][field]
                        aliases_str = " | ".join(aliases[:3])  # 只显示前3个别名
                        if len(aliases) > 3:
                            aliases_str += f" (+{len(aliases)-3} more)"
                        console.print(f"  [cyan]{field}[/cyan]: {aliases_str}")

                    if len(template_data["field_mappings"]) > 10:
                        console.print(f"  [dim]... 还有 {len(template_data['field_mappings']) - 10} 个字段[/dim]")

            console.print(f"\n[green]✓ 共找到 {len(cfg['templates'])} 个模板[/green]")

        except Exception as e:
            console.print("[red]错误：列出模板失败[/red]")
            console.print(f"[red]{e}[/red]")
            raise typer.Exit(code=1)

    elif action == "departments":
        # 列出所有已配置的科室
        try:
            cfg = load_config(config_path)

            if "departments" not in cfg or not cfg["departments"]:
                console.print("[yellow]警告：配置中没有科室定义[/yellow]")
                raise typer.Exit(code=0)

            departments_table = Table(
                title="已配置的科室列表",
                show_header=True,
                header_style="bold cyan",
                caption="使用 --department 参数指定科室"
            )
            departments_table.add_column("科室名称", style="cyan", width=15)
            departments_table.add_column("显示名称", width=20)
            departments_table.add_column("对应模板", width=15)
            departments_table.add_column("描述", style="dim")

            # 获取默认科室
            default_dept = get_default_department(cfg)

            for dept_name, dept_data in cfg["departments"].items():
                name = dept_data.get("name", dept_name)
                template = dept_data.get("template", "standard")
                desc = dept_data.get("description", "-")

                # 标记默认科室
                if dept_name == default_dept:
                    departments_table.add_row(
                        f"[bold]{dept_name}[/bold] [green](默认)[/green]",
                        name,
                        template,
                        desc
                    )
                else:
                    departments_table.add_row(dept_name, name, template, desc)

            console.print(departments_table)

            # 显示默认科室
            console.print(f"\n[bold]默认科室：[/bold] {default_dept}")
            console.print(f"[green]✓ 共找到 {len(cfg['departments'])} 个科室[/green]")

        except Exception as e:
            console.print("[red]错误：列出科室失败[/red]")
            console.print(f"[red]{e}[/red]")
            raise typer.Exit(code=1)

    elif action == "validate":
        # 验证 YAML 语法
        if config_path is None:
            console.print("[red]错误：validate 操作需要指定配置文件路径（--config / -c）[/red]")
            raise typer.Exit(code=1)

        yaml_file = Path(config_path)
        if not yaml_file.exists():
            console.print(f"[red]错误：配置文件不存在: {config_path}[/red]")
            raise typer.Exit(code=1)

        try:
            # 尝试加载配置
            cfg = load_config(str(yaml_file))

            # 基本结构验证
            validation_table = Table(title=f"验证结果: {config_path}", show_header=True, header_style="bold green")
            validation_table.add_column("检查项", style="cyan", width=30)
            validation_table.add_column("状态", width=15)

            validation_table.add_row("文件存在", "[green]✓ 通过[/green]")
            validation_table.add_row("YAML 语法", "[green]✓ 通过[/green]")

            # 检查必需字段
            required_fields = ["version", "templates"]
            for field in required_fields:
                if field in cfg:
                    validation_table.add_row(f"必填字段 '{field}'", "[green]✓ 存在[/green]")
                else:
                    validation_table.add_row(f"必填字段 '{field}'", "[yellow]⚠ 缺失（可选）[/yellow]")

            console.print(validation_table)

            # 检查模板结构
            if "templates" in cfg:
                template_table = Table(title="模板检查", show_header=True, header_style="bold cyan")
                template_table.add_column("模板名", style="cyan", width=15)
                template_table.add_column("名称", width=20)
                template_table.add_column("字段映射", width=15)
                template_table.add_column("状态", width=15)

                for tmpl_name, tmpl_data in cfg["templates"].items():
                    name = tmpl_data.get("name", "-")
                    has_mapping = "✓" if "field_mappings" in tmpl_data else "✗"
                    status = "[green]✓ 正常[/green]" if "field_mappings" in tmpl_data else "[yellow]⚠ 缺失字段[/yellow]"
                    template_table.add_row(tmpl_name, name, has_mapping, status)

                console.print(template_table)

            console.print("\n[green]✓ 配置文件验证通过[/green]")

        except Exception as e:
            console.print("[red]✗ 验证失败[/red]")
            console.print(f"[red]错误类型：{type(e).__name__}[/red]")
            console.print(f"[red]错误信息：{e}[/red]")
            raise typer.Exit(code=1)


@app.command()
def interactive():
    """
    交互式生成护理交班摘要

    通过引导式交互界面，用户按提示输入文件路径、日期、班次等参数，
    无需记忆命令参数。适合不熟悉命令行的用户使用。
    """
    try:
        # 显示欢迎信息
        console.print(Panel.fit(
            "[bold cyan]护理交班摘要 - 交互式生成[/bold cyan]\n"
            "[dim]按提示逐步输入信息，生成交班摘要[/dim]",
            border_style="cyan"
        ))
        console.print()

        # 步骤1：选择数据文件
        console.print("[bold]步骤 1/5：选择护理记录文件[/bold]")
        console.print("[dim]支持 .xlsx, .xls, .csv 格式[/dim]")

        file_prompt = Prompt.ask(
            "[cyan]请输入文件路径[/cyan]",
            default="data/sample/sample_nursing_record.csv"
        )

        file_path = Path(file_prompt)
        if not file_path.exists():
            console.print(f"[red]错误：文件不存在: {file_prompt}[/red]")
            raise typer.Exit(code=1)

        console.print(f"[green]✓ 已选择文件：{file_prompt}[/green]\n")

        # 步骤2：确认日期
        console.print("[bold]步骤 2/5：确认交班日期[/bold]")
        default_date = DateClass.today().strftime("%Y-%m-%d")
        console.print(f"[dim]默认日期：{default_date}[/dim]")

        date_input = Prompt.ask(
            "[cyan]请输入日期（格式：YYYY-MM-DD）[/cyan]",
            default=default_date
        )

        # 简单日期格式验证
        try:
            from datetime import datetime
            parsed_date = datetime.strptime(date_input, "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            console.print("[red]错误：日期格式不正确，请使用 YYYY-MM-DD 格式[/red]")
            raise typer.Exit(code=1)

        console.print(f"[green]✓ 日期已确认：{parsed_date}[/green]\n")

        # 步骤3：选择班次
        console.print("[bold]步骤 3/5：选择班次类型[/bold]")

        shift_options = ["morning", "afternoon", "night"]
        shift_display = ["上午班 (morning)", "下午班 (afternoon)", "夜班 (night)"]

        console.print("[dim]可选班次：[/dim]")
        for i, opt in enumerate(shift_display, 1):
            console.print(f"  {i}. {opt}")

        shift_choice = Prompt.ask(
            "[cyan]请输入序号选择班次 (1-3)[/cyan]",
            default="1"
        )

        try:
            shift_idx = int(shift_choice) - 1
            if shift_idx < 0 or shift_idx >= len(shift_options):
                raise ValueError()
            shift_type = shift_options[shift_idx]
        except ValueError:
            console.print("[yellow]无效选择，默认使用上午班[/yellow]")
            shift_type = "morning"

        console.print(f"[green]✓ 已选择：{shift_type}[/green]\n")

        # 步骤4：选择模板
        console.print("[bold]步骤 4/5：选择输出模板[/bold]")

        template_options = ["plain", "print", "md"]
        template_display = ["纯文本 (plain)", "打印格式化 (print)", "Markdown (md)"]

        console.print("[dim]可选模板：[/dim]")
        for i, opt in enumerate(template_display, 1):
            console.print(f"  {i}. {opt}")

        template_choice = Prompt.ask(
            "[cyan]请输入序号选择模板 (1-3)[/cyan]",
            default="1"
        )

        try:
            template_idx = int(template_choice) - 1
            if template_idx < 0 or template_idx >= len(template_options):
                raise ValueError()
            template_type = template_options[template_idx]
        except ValueError:
            console.print("[yellow]无效选择，默认使用纯文本[/yellow]")
            template_type = "plain"

        console.print(f"[green]✓ 已选择：{template_type}[/green]\n")

        # 步骤5：确认科室
        console.print("[bold]步骤 5/5：确认科室名称[/bold]")

        # 获取可用科室列表
        try:
            config_for_depts = load_config(None)
            dept_list = list_departments(config_for_depts)
            default_dept = get_default_department(config_for_depts)

            if dept_list:
                console.print("[dim]可选科室：[/dim]")
                # 显示默认科室
                for i, dept_name in enumerate(dept_list, 1):
                    if dept_name == default_dept:
                        console.print(f"  {i}. {dept_name} [green](默认)[/green]")
                    else:
                        console.print(f"  {i}. {dept_name}")

                dept_choice = Prompt.ask(
                    "\n[cyan]请输入序号选择科室[/cyan]",
                    default=str(dept_list.index(default_dept) + 1) if default_dept in dept_list else "1"
                )

                try:
                    dept_idx = int(dept_choice) - 1
                    if dept_idx < 0 or dept_idx >= len(dept_list):
                        raise ValueError()
                    department = dept_list[dept_idx]
                except ValueError:
                    console.print(f"[yellow]无效选择，使用默认科室：{default_dept}[/yellow]")
                    department = default_dept
            else:
                console.print("[yellow]警告：配置中没有科室定义，使用自定义输入[/yellow]")
                department = Prompt.ask(
                    "[cyan]请输入科室名称[/cyan]",
                    default="内科"
                )
        except Exception:
            department = Prompt.ask(
                "[cyan]请输入科室名称[/cyan]",
                default="内科"
            )

        console.print(f"[green]✓ 科室已确认：{department}[/green]\n")

        # 确认开始生成
        console.print("[bold]--- 信息确认 ---[/bold]")
        confirm_msg = (
            f"文件：{file_prompt}\n"
            f"日期：{parsed_date}\n"
            f"班次：{shift_type}\n"
            f"模板：{template_type}\n"
            f"科室：{department}"
        )
        console.print(confirm_msg)

        if not Confirm.ask("\n[bold]确认开始生成摘要？[/bold]", default=True):
            console.print("[yellow]已取消操作[/yellow]")
            raise typer.Exit(code=0)

        # 执行摘要生成
        console.print()

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
        ) as progress:
            # 步骤1：加载配置（根据科室确定使用的模板）
            task_config = progress.add_task("[cyan]加载配置...", total=None)
            try:
                config = load_config(None)
                # 根据科室获取对应的模板名称
                try:
                    template_name = get_template_for_department(config, department)
                except DepartmentNotFoundError:
                    console.print(f"[yellow]警告：科室 '{department}' 未在配置中定义，使用标准模板[/yellow]")
                    template_name = "standard"

                get_template_config(config, template_name)
                progress.update(task_config, completed=True)

                field_mapper = FieldMapper()
                field_mapper.load_mapping(config, template_name)
            except Exception as e:
                progress.update(task_config, completed=True)
                console.print(f"[yellow]配置加载跳过（将使用默认字段名）：{e}[/yellow]")
                config = {}
                field_mapper = None

            # 步骤2：读取数据
            task_read = progress.add_task("[cyan]读取护理记录...", total=None)
            try:
                records = load_nursing_records(str(file_path))
                progress.update(task_read, completed=True)

                if not records:
                    progress.update(task_read, completed=True)
                    raise EmptyDataError(
                        file_path=str(file_path),
                        hint="请检查文件内容是否包含有效的表头和数据行"
                    )

                console.print(f"[green]✓ 已读取 {len(records)} 条护理记录[/green]")
            except DataLoaderError as e:
                progress.update(task_read, completed=True)
                console.print("[red]错误：读取文件失败[/red]")
                console.print(f"[red]{e}[/red]")
                raise typer.Exit(code=1)

            # 步骤3：字段映射
            if field_mapper and field_mapper.has_mapping():
                task_map = progress.add_task("[cyan]字段映射...", total=None)
                mapped_records = []
                for raw_record in records:
                    if field_mapper:
                        mapped_record = field_mapper.map_row(raw_record)
                    else:
                        mapped_record = raw_record
                    mapped_records.append(mapped_record)
                progress.update(task_map, completed=True)
                records = mapped_records

            # 步骤4：生成摘要
            task_gen = progress.add_task("[cyan]生成交班摘要...", total=None)
            try:
                summary = generate_shift_summary_with_auto_detect(
                    records=records,
                    date=parsed_date,
                    shift_type=shift_type,
                    department=department,
                    template_name=template_type,
                )
                progress.update(task_gen, completed=True)
            except Exception as e:
                progress.update(task_gen, completed=True)
                console.print("[red]错误：生成摘要失败[/red]")
                console.print(f"[red]{e}[/red]")
                raise typer.Exit(code=1)

        # 显示结果
        console.print("\n[bold green]✓ 摘要生成成功！[/bold green]\n")
        console.print(summary)

    except KeyboardInterrupt:
        console.print("\n\n[yellow]已取消操作[/yellow]")
        raise typer.Exit(code=130)


if __name__ == "__main__":
    app()
