/**
 * CLI 输出格式化器 - 在终端输出格式化的冲突报告
 */

import { ConflictDetectionResult, Violation } from './types';

/**
 * 格式化控制台输出
 */
export function formatConsoleOutput(result: ConflictDetectionResult): string {
  const lines: string[] = [];

  // 标题
  lines.push('╔════════════════════════════════════════════════════════════╗');
  lines.push('║         医保申诉材料逻辑一致性 CP-SAT 检测报告              ║');
  lines.push('╚════════════════════════════════════════════════════════════╝');
  lines.push('');

  // 摘要
  lines.push(formatSummary(result));

  // 冲突列表
  if (result.conflicts.length === 0) {
    lines.push('');
    lines.push(printColoredText('✓ 未检测到逻辑冲突，申诉材料逻辑一致。', 'green'));
  } else {
    lines.push('');
    lines.push('【冲突详情】');
    lines.push('');

    result.conflicts.forEach((violation, index) => {
      lines.push(formatConflictItem(violation, index + 1));
      lines.push('');
    });
  }

  return lines.join('\n');
}

/**
 * 格式化单个冲突项
 */
export function formatConflictItem(violation: Violation, index: number): string {
  const lines: string[] = [];
  const severityColor = getSeverityColor(violation.severity);

  lines.push(`┌─ 冲突 #${index}`);
  lines.push(`│ 规则ID: ${printColoredText(violation.rule_id, 'cyan')}`);
  lines.push(`│ 申诉ID: ${printColoredText(violation.appeal_id || 'N/A', 'cyan')}`);
  lines.push(`│ 严重程度: ${printColoredText(getSeverityStars(violation.severity), severityColor)} (${violation.severity})`);
  lines.push(`│ 违反条件: ${violation.violated_conditions.join(', ') || 'N/A'}`);
  lines.push(`│ 说明: ${violation.explanation}`);
  lines.push('└' + '─'.repeat(50));

  return lines.join('\n');
}

/**
 * 格式化摘要
 */
export function formatSummary(result: ConflictDetectionResult): string {
  const { summary, solver_stats } = result;

  const lines: string[] = [];

  lines.push('【检测摘要】');
  lines.push(`  总冲突数: ${printColoredText(String(summary.total), summary.total > 0 ? 'red' : 'green')}`);
  lines.push(`  求解器状态: ${solver_stats.status}`);
  lines.push(`  求解耗时: ${solver_stats.solve_time_ms}ms`);
  lines.push('');
  lines.push('  按规则类型:');

  for (const [type, count] of Object.entries(summary.by_rule_type)) {
    const color = count > 0 ? 'yellow' : 'green';
    lines.push(`    - ${getRuleTypeName(type)}: ${printColoredText(String(count), color)}`);
  }

  lines.push('');
  lines.push('  按严重程度:');

  for (const [severity, count] of Object.entries(summary.by_severity)) {
    lines.push(`    - ${getSeverityStars(Number(severity))} (严重程度 ${severity}): ${count}`);
  }

  return lines.join('\n');
}

/**
 * 打印进度条
 */
export function printProgressBar(current: number, total: number, width: number = 30): string {
  const filled = Math.round((current / total) * width);
  const empty = width - filled;
  const bar = '█'.repeat(filled) + '░'.repeat(empty);
  const percent = ((current / total) * 100).toFixed(1);

  return `[${bar}] ${percent}% (${current}/${total})`;
}

/**
 * 打印彩色文本
 */
export function printColoredText(text: string, color: string): string {
  const colors: Record<string, string> = {
    red: '\x1b[31m',
    green: '\x1b[32m',
    yellow: '\x1b[33m',
    blue: '\x1b[34m',
    cyan: '\x1b[36m',
    white: '\x1b[37m',
    reset: '\x1b[0m'
  };

  const colorCode = colors[color] || colors.reset;
  const reset = colors.reset;

  return `${colorCode}${text}${reset}`;
}

/**
 * 打印表格
 */
export function printTable(headers: string[], rows: string[][]): string {
  const colWidths = headers.map((h, i) =>
    Math.max(h.length, ...rows.map(r => (r[i] || '').length))
  );

  const lines: string[] = [];

  // 表头
  const headerRow = headers.map((h, i) => h.padEnd(colWidths[i])).join(' │ ');
  lines.push('┌' + colWidths.map(w => '─'.repeat(w)).join('─┼─') + '┐');
  lines.push('│ ' + headerRow + ' │');
  lines.push('├' + colWidths.map(w => '─'.repeat(w)).join('─┼─') + '┤');

  // 数据行
  for (const row of rows) {
    const dataRow = row.map((v, i) => (v || '').toString().padEnd(colWidths[i])).join(' │ ');
    lines.push('│ ' + dataRow + ' │');
  }

  lines.push('└' + colWidths.map(w => '─'.repeat(w)).join('─┴─') + '┘');

  return lines.join('\n');
}

/**
 * 格式化 JSON 输出
 */
export function formatJSON(result: ConflictDetectionResult): string {
  return JSON.stringify(result, null, 2);
}

/**
 * 格式化 CSV 输出
 */
export function formatCSV(result: ConflictDetectionResult): string {
  const lines: string[] = [];

  // 表头
  lines.push('rule_id,appeal_id,severity,violated_conditions,explanation');

  // 数据行
  for (const violation of result.conflicts) {
    lines.push([
      violation.rule_id,
      violation.appeal_id,
      violation.severity.toString(),
      `"${violation.violated_conditions.join(';')}"`,
      `"${violation.explanation.replace(/"/g, '""')}"`
    ].join(','));
  }

  // 摘要
  lines.push('');
  lines.push('# Summary');
  lines.push(`total,${result.summary.total}`);
  lines.push(`status,${result.solver_stats.status}`);
  lines.push(`solve_time_ms,${result.solver_stats.solve_time_ms}`);

  return lines.join('\n');
}

/**
 * 获取严重程度颜色
 */
function getSeverityColor(severity: number): string {
  if (severity >= 4) return 'red';
  if (severity >= 3) return 'yellow';
  if (severity >= 2) return 'cyan';
  return 'green';
}

/**
 * 获取严重程度星标
 */
function getSeverityStars(severity: number): string {
  return '★'.repeat(severity) + '☆'.repeat(5 - severity);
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
