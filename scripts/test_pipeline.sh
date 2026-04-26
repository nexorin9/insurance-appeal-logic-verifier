#!/bin/bash
# 医保申诉材料逻辑一致性校验器 - 集成测试脚本 (Linux/macOS)
# 测试 Python 单独运行和 TypeScript CLI 完整流程

set -e

echo "=========================================="
echo "医保申诉材料逻辑一致性校验器 - 集成测试"
echo "=========================================="

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
DATA_DIR="$PROJECT_DIR/data"

echo ""
echo "步骤 1: 测试 Python 单独运行"
echo "--------------------------------------"

# 进入 Python 目录
cd "$PROJECT_DIR/src/python"

# 检查依赖
echo "检查 Python 依赖..."
python -c "import ortools; import pandas; import openpyxl" 2>/dev/null || {
    echo "错误: 缺少 Python 依赖，请运行: pip install -r requirements.txt"
    exit 1
}

# 运行 Python 检测
echo ""
echo "运行 Python 检测..."
python main.py \
    --appeals "$DATA_DIR/sample_appeals.csv" \
    --rules "$DATA_DIR/sample_rules.json" \
    --output /tmp/test_result \
    --format json \
    --verbose

# 检查输出
if [ -f /tmp/test_result/conflicts.json ]; then
    echo ""
    echo "✓ Python JSON 输出生成成功"
    cat /tmp/test_result/conflicts.json | head -50
else
    echo ""
    echo "✗ Python JSON 输出未生成"
    exit 1
fi

echo ""
echo "步骤 2: 测试 TypeScript CLI"
echo "--------------------------------------"

# 进入 TypeScript 目录
cd "$PROJECT_DIR/src/typescript"

# 检查构建
echo "检查 TypeScript 构建..."
if [ ! -d "dist" ] || [ ! -f "dist/index.js" ]; then
    echo "编译 TypeScript..."
    npm run build
fi

# 运行 TypeScript CLI
echo ""
echo "运行 TypeScript CLI..."
mkdir -p /tmp/ts_test_output
node dist/index.js \
    --appeals "$PROJECT_DIR/data/sample_appeals.csv" \
    --rules "$PROJECT_DIR/data/sample_rules.json" \
    --output /tmp/ts_test_output \
    --format html \
    --verbose

# 检查 HTML 报告生成
if [ -d "/tmp/ts_test_output" ]; then
    echo ""
    echo "✓ TypeScript CLI 执行成功"
    ls -la /tmp/ts_test_output/
else
    echo ""
    echo "✗ TypeScript CLI 执行失败"
    exit 1
fi

echo ""
echo "=========================================="
echo "集成测试完成!"
echo "=========================================="