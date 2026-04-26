/**
 * TypeScript 主入口 - 整合所有模块的主入口
 */

import { runPythonDetection } from './python_runner';
import { loadAll } from './appeal_loader';
import { generateHTMLReport } from './html_reporter';
import { formatConsoleOutput, formatJSON, formatCSV } from './output_formatter';
import { CLIArgs, ConflictDetectionResult } from './types';
import * as fs from 'fs';
import * as path from 'path';

/**
 * 主入口异步函数
 */
export async function main(args: CLIArgs): Promise<void> {
  // 加载数据
  const { appeals, rules } = await loadAll(args.appeals, args.rules);

  // 运行检测
  const result = await runPythonDetection(args.appeals, args.rules, {
    timeout: args.timeout,
    mockLlm: args.mockLlm
  });

  // 输出结果
  await outputResult(result, args);
}

/**
 * 根据 format 参数路由输出
 */
export async function outputResult(
  result: ConflictDetectionResult,
  args: CLIArgs
): Promise<void> {
  switch (args.format) {
    case 'html':
      const htmlPath = path.join(args.output, 'report.html');
      await generateHTMLReport(result, htmlPath);
      console.log(`HTML 报告已生成: ${htmlPath}`);
      break;

    case 'json':
      const jsonPath = path.join(args.output, 'result.json');
      fs.writeFileSync(jsonPath, formatJSON(result), 'utf-8');
      console.log(`JSON 结果已保存: ${jsonPath}`);
      break;

    case 'console':
    default:
      console.log('\n' + formatConsoleOutput(result));
      break;
  }
}

/**
 * 处理错误
 */
export function handleError(error: Error): void {
  console.error('错误:', error.message);
  process.exit(1);
}

// 导入模块供测试使用
export { loadAll } from './appeal_loader';
export { runPythonDetection } from './python_runner';
export { generateHTMLReport } from './html_reporter';
export { formatConsoleOutput, formatJSON, formatCSV } from './output_formatter';

// 直接运行时执行
if (require.main === module) {
  // 委托给 cli.ts 的 run 函数处理
  const { run } = require('./cli');
  run().catch(console.error);
}
