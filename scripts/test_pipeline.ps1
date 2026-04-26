# 医保申诉材料逻辑一致性校验器 - 集成测试脚本 (Windows)
# 测试 Python 单独运行和 TypeScript CLI 完整流程

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "医保申诉材料逻辑一致性校验器 - 集成测试" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# 获取脚本所在目录
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
$DataDir = Join-Path $ProjectDir "data"

Write-Host ""
Write-Host "步骤 1: 测试 Python 单独运行" -ForegroundColor Yellow
Write-Host "--------------------------------------"

# 进入 Python 目录
Set-Location (Join-Path $ProjectDir "src\python")

# 检查依赖
Write-Host "检查 Python 依赖..."
try {
    python -c "import ortools; import pandas; import openpyxl" 2>$null
} catch {
    Write-Host "错误: 缺少 Python 依赖，请运行: pip install -r requirements.txt" -ForegroundColor Red
    exit 1
}

# 运行 Python 检测
Write-Host ""
Write-Host "运行 Python 检测..." -ForegroundColor Yellow
python main.py `
    --appeals "$DataDir\sample_appeals.csv" `
    --rules "$DataDir\sample_rules.json" `
    --output C:\temp\test_result `
    --format json `
    --verbose

# 检查输出
$OutputFile = "C:\temp\test_result\conflicts.json"
if (Test-Path $OutputFile) {
    Write-Host ""
    Write-Host "✓ Python JSON 输出生成成功" -ForegroundColor Green
    Get-Content $OutputFile | Select-Object -First 50
} else {
    Write-Host ""
    Write-Host "✗ Python JSON 输出未生成" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "步骤 2: 测试 TypeScript CLI" -ForegroundColor Yellow
Write-Host "--------------------------------------"

# 进入 TypeScript 目录
Set-Location (Join-Path $ProjectDir "src\typescript")

# 检查构建
Write-Host "检查 TypeScript 构建..."
if (-not (Test-Path "dist\index.js")) {
    Write-Host "编译 TypeScript..."
    npm run build
}

# 运行 TypeScript CLI
Write-Host ""
Write-Host "运行 TypeScript CLI..." -ForegroundColor Yellow
New-Item -ItemType Directory -Path "C:\temp\ts_test_output" -Force | Out-Null

node dist/index.js `
    --appeals "$ProjectDir\data\sample_appeals.csv" `
    --rules "$ProjectDir\data\sample_rules.json" `
    --output "C:\temp\ts_test_output" `
    --format html `
    --verbose

# 检查输出
if (Test-Path "C:\temp\ts_test_output") {
    Write-Host ""
    Write-Host "✓ TypeScript CLI 执行成功" -ForegroundColor Green
    Get-ChildItem "C:\temp\ts_test_output"
} else {
    Write-Host ""
    Write-Host "✗ TypeScript CLI 执行失败" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "集成测试完成!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan