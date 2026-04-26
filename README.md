# 医保申诉材料逻辑一致性 CP-SAT 校验器

将医保申诉规则建模为逻辑约束，用 OR-Tools CP-SAT 验证申诉材料的逻辑自洽性，输出约束冲突清单和整改建议。

## 功能特性

- **CP-SAT 约束求解**：将医保申诉规则（互斥、蕴含、数量限制、时间窗口）建模为 SAT 约束
- **多格式数据加载**：支持 CSV、JSON、Excel 格式的申诉数据和规则配置
- **冲突检测引擎**：自动检测申诉材料中的逻辑矛盾和违规点
- **Mock LLM 解释生成**：为每个冲突生成自然语言解释和整改建议
- **多输出格式**：支持 JSON、HTML、Console 三种输出格式
- **HTML 可视化报告**：生成带统计图表的交互式 HTML 报告

## 技术架构

- **Python 层**：OR-Tools CP-SAT 求解器、数据处理、规则建模
- **TypeScript 层**：CLI 交互界面、HTML 报告生成、项目构建

## 快速开始

### 依赖安装

```bash
# Python 依赖
pip install -r requirements.txt

# Node.js 依赖
cd src/typescript
npm install
npm run build
```

### 运行示例

```bash
# Python 单独运行
python src/python/main.py --appeals data/sample_appeals.csv --rules data/sample_rules.json --output /tmp/result.json --format json --verbose

# TypeScript CLI
node dist/index.js --appeals data/sample_appeals.csv --rules data/sample_rules.json --output ./output --format html
```

## 命令行参数

### Python 主入口

- `--appeals <path>`：申诉数据文件路径
- `--rules <path>`：规则配置文件路径
- `--output <path>`：输出文件路径
- `--format json|csv|console`：输出格式
- `--timeout <seconds>`：求解器超时时间（默认 30 秒）
- `--mock-llm`：使用 Mock LLM 生成解释
- `--verbose`：打印详细统计信息
- `--debug`：打印调试日志

### TypeScript CLI

- `--appeals <path>`：申诉数据文件路径（必选）
- `--rules <path>`：规则配置文件路径（必选）
- `--output <path>`：输出目录（默认 output/）
- `--format json|html|console`：输出格式
- `--python-path <path>`：Python 解释器路径（默认 python）
- `--mock-llm`：使用 Mock LLM
- `--verbose`：打印详细输出

## 规则配置说明

### 规则类型

1. **MutualExclusionRule（互斥规则）**：两个条件不能同时为真
2. **ImplicationRule（蕴含规则）**：条件A为真则条件B必须为真
3. **CardinalityRule（数量限制）**：某类操作不超过N次
4. **TimeWindowRule（时间窗口）**：某操作在时间窗口内必须完成

### 规则配置示例

```json
{
  "rule_id": "ME001",
  "rule_type": "mutual_exclusion",
  "description": "抗菌药物和抗病毒药物不能同时使用",
  "severity": 3,
  "conditions": ["has_antibiotic", "has_antiviral"]
}
```

## 输出格式说明

### JSON 输出

```json
{
  "conflicts": [
    {
      "rule_id": "ME001",
      "appeal_id": "A001",
      "violated_conditions": ["has_antibiotic", "has_antiviral"],
      "explanation": "抗菌药物和抗病毒药物不能同时使用",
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

## 目录结构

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
