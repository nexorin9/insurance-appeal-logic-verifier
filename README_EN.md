# Insurance Appeal Logic Consistency CP-SAT Verifier

Models medical insurance appeal rules as logical constraints, uses OR-Tools CP-SAT to verify logical consistency of appeal materials, and outputs constraint conflict lists with remediation suggestions.

## Features

- **CP-SAT Constraint Solving**: Models medical insurance appeal rules (mutual exclusion, implication, cardinality limits, time windows) as SAT constraints
- **Multi-format Data Loading**: Supports CSV, JSON, Excel formats for appeal data and rule configurations
- **Conflict Detection Engine**: Automatically detects logical contradictions and violations in appeal materials
- **Mock LLM Explanation Generation**: Generates natural language explanations and remediation suggestions for each conflict
- **Multiple Output Formats**: Supports JSON, HTML, and Console output formats
- **HTML Visualization Report**: Generates interactive HTML reports with statistical charts

## Technical Architecture

- **Python Layer**: OR-Tools CP-SAT solver, data processing, rule modeling
- **TypeScript Layer**: CLI interactive interface, HTML report generation, project build

## Quick Start

### Dependency Installation

```bash
# Python dependencies
pip install -r requirements.txt

# Node.js dependencies
cd src/typescript
npm install
npm run build
```

### Running Examples

```bash
# Python standalone
python src/python/main.py --appeals data/sample_appeals.csv --rules data/sample_rules.json --output /tmp/result.json --format json --verbose

# TypeScript CLI
node dist/index.js --appeals data/sample_appeals.csv --rules data/sample_rules.json --output ./output --format html
```

## Command Line Arguments

### Python Main Entry

- `--appeals <path>`: Appeal data file path
- `--rules <path>`: Rule configuration file path
- `--output <path>`: Output file path
- `--format json|csv|console`: Output format
- `--timeout <seconds>`: Solver timeout in seconds (default 30)
- `--mock-llm`: Use Mock LLM to generate explanations
- `--verbose`: Print detailed statistics
- `--debug`: Print debug logs

### TypeScript CLI

- `--appeals <path>`: Appeal data file path (required)
- `--rules <path>`: Rule configuration file path (required)
- `--output <path>`: Output directory (default output/)
- `--format json|html|console`: Output format
- `--python-path <path>`: Python interpreter path (default python)
- `--mock-llm`: Use Mock LLM
- `--verbose`: Print verbose output

## Rule Configuration Guide

### Rule Types

1. **MutualExclusionRule**: Two conditions cannot both be true
2. **ImplicationRule**: If condition A is true, condition B must be true
3. **CardinalityRule**: A certain type of operation occurs no more than N times
4. **TimeWindowRule**: A certain operation must be completed within a time window

### Rule Configuration Example

```json
{
  "rule_id": "ME001",
  "rule_type": "mutual_exclusion",
  "description": "Antibiotics and antiviral drugs cannot be used simultaneously",
  "severity": 3,
  "conditions": ["has_antibiotic", "has_antiviral"]
}
```

## Output Format Guide

### JSON Output

```json
{
  "conflicts": [
    {
      "rule_id": "ME001",
      "appeal_id": "A001",
      "violated_conditions": ["has_antibiotic", "has_antiviral"],
      "explanation": "Antibiotics and antiviral drugs cannot be used simultaneously",
      "severity": 3
    }
  ],
  "summary": {
    "total": 1,
    "by_rule_type": {"mutual_exclusion": 1},
    "by_severity": {"3": 1}
  },
  "solver_stats": {
    "solve_time_ms": 15,
    "status": "SAT",
    "num_variables": 10,
    "num_constraints": 5
  }
}
```

## Directory Structure

```
insurance-appeal-logic-verifier/
├── .gitignore
├── README.md
├── requirements.txt
├── data/
│   ├── sample_appeals.csv
│   ├── sample_rules.json
│   └── sample_insurance_rules.json
├── templates/
│   └── report_template.html
├── src/
│   ├── python/
│   │   ├── main.py
│   │   ├── rules_model.py
│   │   ├── data_loader.py
│   │   ├── cp_sat_builder.py
│   │   ├── solver.py
│   │   ├── conflict_detector.py
│   │   ├── appeal_parser.py
│   │   ├── mock_llm.py
│   │   └── config.py
│   └── typescript/
│       ├── package.json
│       ├── tsconfig.json
│       └── src/
│           ├── index.ts
│           ├── cli.ts
│           ├── types.ts
│           ├── appeal_loader.ts
│           ├── python_runner.ts
│           ├── html_reporter.ts
│           ├── output_formatter.ts
│           └── config.ts
└── scripts/
    ├── test_pipeline.sh
    └── test_pipeline.ps1
```

---

## Support the Author

If you find this project helpful, your support is appreciated!
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Currency | Address |
|----------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |