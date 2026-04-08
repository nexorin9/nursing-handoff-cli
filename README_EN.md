# Nursing Handoff CLI Tool

**Nursing Handoff CLI** - Reads shift nursing records (Excel/CSV) and generates structured shift handoff summaries. CLI output can be directly copied, printed, or exported. Pure rule engine, no LLM in the main path, avoiding hallucination risks.

## Features

- Supports **Excel** (.xlsx) and **CSV** (.csv/.tsv) nursing record reading
- Multiple template outputs: plain text, Markdown, print-formatted text
- Multiple format exports: TXT, HTML, JSON
- Multi-campus/department configuration support
- Custom shift times (A-shift/P-shift/N-shift)
- Interactive guided generation
- Beautified CLI output (Rich library)

## Installation

```bash
# Clone the project
git clone <repository-url>
cd nursing-handoff-cli

# Install dependencies
pip install -r requirements.txt

# Local install (optional)
pip install .
```

## Quick Start

```bash
# Generate handoff summary (default plain text format)
python -m nursing_handoff_cli generate data/sample/sample_nursing_record.xlsx --date 2026-04-08 --shift morning

# Use Markdown template
python -m nursing_handoff_cli generate data/sample/sample_nursing_record.xlsx --date 2026-04-08 --shift morning --template md

# Export as HTML
python -m nursing_handoff_cli export data/sample/sample_nursing_record.xlsx --date 2026-04-08 --shift morning --format html --output-dir ./output

# Interactive generation
python -m nursing_handoff_cli interactive

# View configuration
python -m nursing_handoff_cli config show
python -m nursing_handoff_cli config templates
```

## Command Reference

### generate - Generate Summary

```bash
python -m nursing_handoff_cli generate <file> --date <YYYY-MM-DD> --shift <morning|afternoon|night> [--template <plain|print|md>] [--output <file>]
```

Parameters:
- `file`: Nursing record file path (required)
- `--date`: Handoff date, defaults to today
- `--shift`: Shift type (morning/afternoon/night)
- `--template`: Output template (plain/print/md), defaults to plain
- `--output`: Output file path, defaults to stdout

### export - Export

```bash
python -m nursing_handoff_cli export <file> --date <YYYY-MM-DD> --shift <shift> --format <txt|html|json> --output-dir <dir>
```

### config - Configuration Management

```bash
# Show current configuration
python -m nursing_handoff_cli config show

# List available templates
python -m nursing_handoff_cli config templates

# Validate configuration file
python -m nursing_handoff_cli config validate <yaml_path>
```

### interactive - Interactive Generation

Guided interactive summary generation, no need to memorize command parameters.

## Configuration

Configuration file is located at `config/default_config.yaml`, supports:
- Field mapping configuration
- Multi-department templates (Internal Medicine, Surgery, Emergency, ICU, etc.)
- Custom shift times

## Project Structure

```
nursing-handoff-cli/
├── src/nursing_handoff_cli/
│   ├── __init__.py
│   ├── main.py          # CLI entry point
│   ├── config_loader.py # YAML configuration loader
│   ├── excel_reader.py  # Excel reader
│   ├── csv_reader.py    # CSV reader
│   ├── data_loader.py   # Unified data loader
│   ├── models.py        # Data models
│   ├── field_mapper.py  # Field mapping
│   ├── summary_engine.py # Summary generation engine
│   ├── logger.py        # Logging system
│   └── exceptions.py     # Error class definitions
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

## Development

```bash
# Run tests
pytest -v

# Generate coverage report
pytest --cov=src/nursing_handoff_cli --cov-report=html

# Lint
ruff check src/
```

## Dependencies

- **typer**: CLI framework
- **openpyxl**: Excel file reading
- **pyyaml**: YAML configuration parsing
- **jinja2**: Template rendering
- **rich**: Beautified CLI output
- **pytest**: Unit testing

## License

MIT

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
