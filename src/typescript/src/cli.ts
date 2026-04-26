/**
 * TypeScript CLI 交互界面 - 医保申诉材料逻辑一致性 CP-SAT 校验器
 */

import { Command } from 'commander';
import * as path from 'path';
import * as fs from 'fs';
import { loadAll } from './appeal_loader';
import { runPythonDetection } from './python_runner';
import { generateHTMLReport } from './html_reporter';
import { formatConsoleOutput, formatJSON, formatCSV } from './output_formatter';
import { RuleConfigManager, interactiveRuleEditor } from './config_manager';
import { CLIArgs, ConflictDetectionResult } from './types';

const program = new Command();

program
  .name('insurance-appeal-logic-verifier')
  .description('医保申诉材料逻辑一致性 CP-SAT 校验器')
  .version('1.0.0');

program
  .option('--appeals <path>', '申诉数据文件路径 (必选)', '')
  .option('--rules <path>', '规则配置文件路径 (必选)', '')
  .option('--output <path>', '输出目录路径 (默认 output/)', 'output/')
  .option('--format <type>', '输出格式: json|html|console (默认 console)', 'console')
  .option('--python-path <path>', 'Python 解释器路径 (默认 python)', 'python')
  .option('--mock-llm', '使用 Mock LLM 生成解释', false)
  .option('--verbose', '显示详细输出', false)
  .option('--debug', '显示调试信息', false)
  .option('--timeout <seconds>', 'CP-SAT 求解超时时间（秒）', '30')
  .option('--add-rule', '进入交互式规则配置模式', false)
  .option('--list-rules', '列出所有规则', false)
  .option('--edit-rule <ruleId>', '编辑指定规则')
  .option('--remove-rule <ruleId>', '删除指定规则');

/**
 * 运行入口
 */
async function run(): Promise<void> {
  program.parse(process.argv);
  const options = program.opts();

  // 规则配置管理模式
  if (options.addRule) {
    if (!options.rules) {
      console.error('错误: 规则配置模式需要 --rules 参数指定规则文件路径');
      process.exit(1);
    }
    await interactiveRuleEditor(options.rules);
    return;
  }

  if (options.listRules) {
    if (!options.rules) {
      console.error('错误: 列出规则需要 --rules 参数指定规则文件路径');
      process.exit(1);
    }
    const manager = new RuleConfigManager(options.rules);
    manager.listRules();
    return;
  }

  if (options.editRule) {
    if (!options.rules) {
      console.error('错误: 编辑规则需要 --rules 参数指定规则文件路径');
      process.exit(1);
    }
    const manager = new RuleConfigManager(options.rules);
    await manager.editRule(options.editRule);
    return;
  }

  if (options.removeRule) {
    if (!options.rules) {
      console.error('错误: 删除规则需要 --rules 参数指定规则文件路径');
      process.exit(1);
    }
    const manager = new RuleConfigManager(options.rules);
    manager.removeRule(options.removeRule);
    return;
  }

  // 参数校验
  if (!options.appeals) {
    console.error('错误: 必须指定 --appeals 参数');
    process.exit(1);
  }
  if (!options.rules) {
    console.error('错误: 必须指定 --rules 参数');
    process.exit(1);
  }

  // 检查文件是否存在
  if (!fs.existsSync(options.appeals)) {
    console.error(`错误: 申诉数据文件不存在: ${options.appeals}`);
    process.exit(1);
  }
  if (!fs.existsSync(options.rules)) {
    console.error(`错误: 规则配置文件不存在: ${options.rules}`);
    process.exit(1);
  }

  // 确保输出目录存在
  if (!fs.existsSync(options.output)) {
    fs.mkdirSync(options.output, { recursive: true });
  }

  const args: CLIArgs = {
    appeals: options.appeals,
    rules: options.rules,
    output: options.output,
    format: options.format as 'json' | 'html' | 'console',
    pythonPath: options.pythonPath,
    mockLlm: options.mockLlm,
    verbose: options.verbose,
    debug: options.debug,
    timeout: parseInt(options.timeout) || 30
  };

  if (args.verbose) {
    console.log('='.repeat(60));
    console.log('医保申诉材料逻辑一致性 CP-SAT 校验器');
    console.log('='.repeat(60));
    console.log(`申诉数据: ${args.appeals}`);
    console.log(`规则配置: ${args.rules}`);
    console.log(`输出目录: ${args.output}`);
    console.log(`输出格式: ${args.format}`);
    console.log(`Python 路径: ${args.pythonPath}`);
    console.log(`超时时间: ${args.timeout}s`);
    console.log('='.repeat(60));
  }

  try {
    // 加载数据
    if (args.verbose) console.log('正在加载数据...');
    const { appeals, rules } = await loadAll(args.appeals, args.rules);
    if (args.verbose) {
      console.log(`加载完成: ${appeals.length} 条申诉记录, ${rules.length} 条规则`);
    }

    // 运行检测
    if (args.verbose) console.log('正在运行 CP-SAT 检测...');
    const result = await runPythonDetection(args.appeals, args.rules, {
      timeout: args.timeout,
      mockLlm: args.mockLlm
    });

    // 输出结果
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

    // 输出摘要统计
    if (args.verbose) {
      console.log('\n' + '='.repeat(60));
      console.log('检测摘要');
      console.log('='.repeat(60));
      console.log(`总冲突数: ${result.summary.total}`);
      console.log(`按规则类型:`);
      for (const [type, count] of Object.entries(result.summary.by_rule_type)) {
        console.log(`  - ${type}: ${count}`);
      }
      console.log(`按严重程度:`);
      for (const [severity, count] of Object.entries(result.summary.by_severity)) {
        console.log(`  - 严重程度 ${severity}: ${count}`);
      }
      console.log(`求解器状态: ${result.solver_stats.status}`);
      console.log(`求解耗时: ${result.solver_stats.solve_time_ms}ms`);
      console.log('='.repeat(60));
    }

  } catch (error) {
    console.error('错误:', error instanceof Error ? error.message : String(error));
    if (args.debug) {
      console.error('详细调试信息:', error);
    }
    process.exit(1);
  }
}

// 导出模块
export { run, program };

// 直接运行时执行
if (require.main === module) {
  run().catch(console.error);
}
