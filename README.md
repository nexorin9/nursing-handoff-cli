# 护理交接班摘要 CLI 工具

**Nursing Handoff CLI** - 读取当班护理记录（Excel/CSV），按结构化模板生成交班摘要，CLI 输出可直接复制、打印或导出。纯规则引擎，无需 LLM 主路径，避免幻觉风险。

## 功能特性

- 支持 **Excel**（.xlsx）和 **CSV**（.csv/.tsv）格式的护理记录读取
- 多模板输出：纯文本、Markdown、打印格式化文本
- 多格式导出：TXT、HTML、JSON
- 支持多院区/多科室配置
- 自定义班次时间（A班/P班/N班）
- 交互式引导生成
- 美化 CLI 输出（Rich 库）

## 安装

```bash
# 克隆项目
git clone <repository-url>
cd nursing-handoff-cli

# 安装依赖
pip install -r requirements.txt

# 本地安装（可选）
pip install .
```

## 快速开始

```bash
# 生成交班摘要（默认纯文本格式）
python -m nursing_handoff_cli generate data/sample/sample_nursing_record.xlsx --date 2026-04-08 --shift morning

# 使用 Markdown 模板
python -m nursing_handoff_cli generate data/sample/sample_nursing_record.xlsx --date 2026-04-08 --shift morning --template md

# 导出为 HTML
python -m nursing_handoff_cli export data/sample/sample_nursing_record.xlsx --date 2026-04-08 --shift morning --format html --output-dir ./output

# 交互式生成
python -m nursing_handoff_cli interactive

# 查看配置
python -m nursing_handoff_cli config show
python -m nursing_handoff_cli config templates
```

## 命令说明

### generate - 生成摘要

```bash
python -m nursing_handoff_cli generate <file> --date <YYYY-MM-DD> --shift <morning|afternoon|night> [--template <plain|print|md>] [--output <file>]
```

参数：
- `file`：护理记录文件路径（必填）
- `--date`：交班日期，默认为今日
- `--shift`：班次类型（morning/afternoon/night）
- `--template`：输出模板（plain/print/md），默认为 plain
- `--output`：输出文件路径，默认为标准输出

### export - 导出

```bash
python -m nursing_handoff_cli export <file> --date <YYYY-MM-DD> --shift <shift> --format <txt|html|json> --output-dir <dir>
```

### config - 配置管理

```bash
# 显示当前配置
python -m nursing_handoff_cli config show

# 列出可用模板
python -m nursing_handoff_cli config templates

# 验证配置文件
python -m nursing_handoff_cli config validate <yaml_path>
```

### interactive - 交互式生成

引导式交互生成摘要，无需记忆命令参数。

## 配置说明

配置文件位于 `config/default_config.yaml`，支持：
- 字段映射配置
- 多科室模板（内科、外科、急诊、ICU 等）
- 自定义班次时间

## 项目结构

```
nursing-handoff-cli/
├── src/nursing_handoff_cli/
│   ├── __init__.py
│   ├── main.py          # CLI 入口
│   ├── config_loader.py # YAML 配置加载
│   ├── excel_reader.py  # Excel 读取
│   ├── csv_reader.py    # CSV 读取
│   ├── data_loader.py   # 统一数据加载
│   ├── models.py        # 数据模型
│   ├── field_mapper.py  # 字段映射
│   ├── summary_engine.py # 摘要生成引擎
│   ├── logger.py        # 日志系统
│   └── exceptions.py     # 错误类定义
├── templates/
│   ├── shift_summary.txt.j2
│   ├── shift_summary.md.j2
│   ├── shift_summary_print.txt.j2
│   └── shift_summary.json.j2
├── tests/
├── data/sample/
├── requirements.txt
└── README.md
```

## 开发

```bash
# 运行测试
pytest -v

# 生成覆盖率报告
pytest --cov=src/nursing_handoff_cli --cov-report=html

# Lint 检查
ruff check src/
```

## 依赖

- **typer**: CLI 框架
- **openpyxl**: Excel 文件读取
- **pyyaml**: YAML 配置解析
- **jinja2**: 模板渲染
- **rich**: 美化 CLI 输出
- **pytest**: 单元测试

## License

MIT

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
