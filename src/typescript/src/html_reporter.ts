/**
 * HTML 报告生成器 - 生成可交互的 HTML 冲突报告页面
 */

import * as fs from 'fs';
import * as path from 'path';
import { ConflictDetectionResult, Violation, ConflictSummary } from './types';

/**
 * 生成 HTML 报告
 */
export async function generateHTMLReport(
  result: ConflictDetectionResult,
  outputPath: string
): Promise<void> {
  const html = generateReportHeader() +
    generateSummarySection(result) +
    generateConflictTable(result.conflicts) +
    generateSeverityChart(result.summary) +
    generateFooter();

  // 确保输出目录存在
  const dir = path.dirname(outputPath);
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
  }

  fs.writeFileSync(outputPath, html, 'utf-8');
}

/**
 * 生成报告头部（包含 CSS 样式）
 */
function generateReportHeader(): string {
  return `<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>医保申诉材料逻辑一致性检测报告</title>
  <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
  <style>
    * {
      margin: 0;
      padding: 0;
      box-sizing: border-box;
    }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
      background: #f5f5f5;
      color: #333;
      line-height: 1.6;
    }
    .container {
      max-width: 1200px;
      margin: 0 auto;
      padding: 20px;
    }
    .header {
      background: linear-gradient(135deg, #1a73e8 0%, #0d47a1 100%);
      color: white;
      padding: 30px;
      border-radius: 10px;
      margin-bottom: 20px;
      box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .header h1 {
      font-size: 28px;
      margin-bottom: 10px;
    }
    .header p {
      opacity: 0.9;
      font-size: 14px;
    }
    .card {
      background: white;
      border-radius: 10px;
      padding: 20px;
      margin-bottom: 20px;
      box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    .card h2 {
      font-size: 18px;
      color: #1a73e8;
      margin-bottom: 15px;
      padding-bottom: 10px;
      border-bottom: 2px solid #e0e0e0;
    }
    .stats-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 15px;
      margin-bottom: 20px;
    }
    .stat-item {
      background: #f8f9fa;
      padding: 15px;
      border-radius: 8px;
      text-align: center;
    }
    .stat-value {
      font-size: 32px;
      font-weight: bold;
      color: #1a73e8;
    }
    .stat-label {
      font-size: 14px;
      color: #666;
      margin-top: 5px;
    }
    .severity-badge {
      display: inline-block;
      padding: 4px 12px;
      border-radius: 20px;
      font-size: 12px;
      font-weight: bold;
    }
    .severity-1 { background: #e8f5e9; color: #2e7d32; }
    .severity-2 { background: #fff3e0; color: #ef6c00; }
    .severity-3 { background: #ffebee; color: #c62828; }
    .severity-4 { background: #f3e5f5; color: #7b1fa2; }
    .severity-5 { background: #e3f2fd; color: #1565c0; }
    table {
      width: 100%;
      border-collapse: collapse;
      margin-top: 15px;
    }
    th, td {
      padding: 12px;
      text-align: left;
      border-bottom: 1px solid #e0e0e0;
    }
    th {
      background: #f8f9fa;
      font-weight: 600;
      color: #333;
    }
    tr:hover {
      background: #f5f5f5;
    }
    .rule-type-mutual_exclusion { color: #c62828; }
    .rule-type-implication { color: #1565c0; }
    .rule-type-cardinality { color: #2e7d32; }
    .rule-type-time_window { color: #ef6c00; }
    .chart-container {
      width: 100%;
      height: 300px;
    }
    .footer {
      text-align: center;
      padding: 20px;
      color: #666;
      font-size: 14px;
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>医保申诉材料逻辑一致性检测报告</h1>
      <p>生成时间: ${new Date().toLocaleString('zh-CN')}</p>
    </div>
`;
}

/**
 * 生成摘要区
 */
function generateSummarySection(result: ConflictDetectionResult): string {
  const { summary, solver_stats } = result;

  return `
    <div class="card">
      <h2>检测摘要</h2>
      <div class="stats-grid">
        <div class="stat-item">
          <div class="stat-value">${summary.total}</div>
          <div class="stat-label">总冲突数</div>
        </div>
        <div class="stat-item">
          <div class="stat-value">${solver_stats.status}</div>
          <div class="stat-label">求解器状态</div>
        </div>
        <div class="stat-item">
          <div class="stat-value">${solver_stats.solve_time_ms}ms</div>
          <div class="stat-label">求解耗时</div>
        </div>
        <div class="stat-item">
          <div class="stat-value">${solver_stats.num_variables}</div>
          <div class="stat-label">变量数</div>
        </div>
      </div>
      <div style="margin-top: 20px;">
        <strong>按规则类型统计：</strong>
        <ul style="margin-top: 10px; padding-left: 20px;">
          ${Object.entries(summary.by_rule_type).map(([type, count]) =>
            `<li class="rule-type-${type}">${getRuleTypeName(type)}: ${count} 条</li>`
          ).join('')}
        </ul>
      </div>
      <div style="margin-top: 20px;">
        <strong>按严重程度统计：</strong>
        <ul style="margin-top: 10px; padding-left: 20px;">
          ${Object.entries(summary.by_severity).sort(([a], [b]) => Number(b) - Number(a)).map(([severity, count]) =>
            `<li>严重程度 ${severity}: ${count} 条 ${getSeverityStars(Number(severity))}</li>`
          ).join('')}
        </ul>
      </div>
    </div>
  `;
}

/**
 * 生成冲突表格
 */
function generateConflictTable(conflicts: Violation[]): string {
  if (conflicts.length === 0) {
    return `
      <div class="card">
        <h2>冲突详情</h2>
        <p style="text-align: center; padding: 40px; color: #2e7d32; font-size: 18px;">
          未检测到逻辑冲突，申诉材料逻辑一致。
        </p>
      </div>
    `;
  }

  const rows = conflicts.map((c, i) => `
    <tr>
      <td>${i + 1}</td>
      <td><code>${c.rule_id}</code></td>
      <td><span class="severity-badge severity-${c.severity}">${c.severity}</span></td>
      <td><code>${c.appeal_id || 'N/A'}</code></td>
      <td>${c.violated_conditions.join(', ') || 'N/A'}</td>
      <td>${c.explanation}</td>
    </tr>
  `).join('');

  return `
    <div class="card">
      <h2>冲突详情</h2>
      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>规则ID</th>
            <th>严重程度</th>
            <th>申诉ID</th>
            <th>违反条件</th>
            <th>说明</th>
          </tr>
        </thead>
        <tbody>
          ${rows}
        </tbody>
      </table>
    </div>
  `;
}

/**
 * 生成严重程度图表
 */
function generateSeverityChart(summary: ConflictSummary): string {
  return `
    <div class="card">
      <h2>冲突分析图表</h2>
      <div id="chart" class="chart-container"></div>
    </div>
    <script>
      const chart = echarts.init(document.getElementById('chart'));
      chart.setOption({
        tooltip: { trigger: 'item' },
        legend: { bottom: 0 },
        series: [
          {
            name: '冲突统计',
            type: 'pie',
            radius: ['40%', '70%'],
            avoidLabelOverlap: false,
            itemStyle: { borderRadius: 10, borderColor: '#fff', borderWidth: 2 },
            label: { show: true, formatter: '{b}: {c} ({d}%)' },
            data: [
              ${Object.entries(summary.by_rule_type).map(([type, count]) =>
                `{ value: ${count}, name: '${getRuleTypeName(type)}' }`
              ).join(',\n              ')}
            ]
          }
        ]
      });
      window.addEventListener('resize', () => chart.resize());
    </script>
  `;
}

/**
 * 生成页脚
 */
function generateFooter(): string {
  return `
    <div class="footer">
      <p>医保申诉材料逻辑一致性 CP-SAT 校验器 | 生成时间: ${new Date().toISOString()}</p>
    </div>
  </div>
</body>
</html>
  `;
}

/**
 * 获取规则类型显示名称
 */
function getRuleTypeName(type: string): string {
  const names: Record<string, string> = {
    'mutual_exclusion': '互斥规则',
    'implication': '蕴含规则',
    'cardinality': '数量限制',
    'time_window': '时间窗口'
  };
  return names[type] || type;
}

/**
 * 获取严重程度星标
 */
function getSeverityStars(severity: number): string {
  return '★'.repeat(severity) + '☆'.repeat(5 - severity);
}
