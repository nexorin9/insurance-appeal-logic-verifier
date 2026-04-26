/**
 * 规则配置管理器 - 交互式规则配置编辑器
 * 支持添加、编辑、列出、删除规则配置
 */

import * as fs from 'fs';
import * as path from 'path';
import * as readline from 'readline';
import { Rule, RuleCondition } from './types';

export interface RuleEditorOptions {
  autoSave?: boolean;
}

/**
 * 规则配置编辑器类
 */
export class RuleConfigManager {
  private filePath: string;
  private rules: Rule[] = [];
  private autoSave: boolean;

  constructor(filePath: string, options: RuleEditorOptions = {}) {
    this.filePath = filePath;
    this.autoSave = options.autoSave ?? true;
    this.loadRules();
  }

  /**
   * 从文件加载规则
   */
  private loadRules(): void {
    if (fs.existsSync(this.filePath)) {
      try {
        const data = JSON.parse(fs.readFileSync(this.filePath, 'utf-8'));
        this.rules = data.rules || [];
      } catch (e) {
        console.error(`加载规则文件失败: ${this.filePath}`);
        this.rules = [];
      }
    }
  }

  /**
   * 保存规则到文件
   */
  private saveRules(): void {
    const dir = path.dirname(this.filePath);
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true });
    }
    fs.writeFileSync(this.filePath, JSON.stringify({ rules: this.rules }, null, 2), 'utf-8');
  }

  /**
   * 创建 readline 接口
   */
  public createInterface(): readline.Interface {
    return readline.createInterface({
      input: process.stdin,
      output: process.stdout
    });
  }

  /**
   * 提示用户输入
   */
  private prompt(question: string): Promise<string> {
    return new Promise((resolve) => {
      const rl = this.createInterface();
      rl.question(question, (answer) => {
        rl.close();
        resolve(answer.trim());
      });
    });
  }

  /**
   * 提示用户输入数字
   */
  private promptNumber(question: string, defaultValue?: number): Promise<number> {
    return new Promise(async (resolve) => {
      const answer = await this.prompt(question);
      if (!answer && defaultValue !== undefined) {
        resolve(defaultValue);
      } else {
        const num = parseInt(answer, 10);
        resolve(isNaN(num) ? (defaultValue || 0) : num);
      }
    });
  }

  /**
   * 提示用户选择
   */
  private async promptChoice(question: string, choices: string[]): Promise<string> {
    console.log(`\n${question}`);
    choices.forEach((choice, idx) => {
      console.log(`  ${idx + 1}. ${choice}`);
    });
    const answer = await this.prompt('\n请选择: ');
    const idx = parseInt(answer, 10) - 1;
    if (idx >= 0 && idx < choices.length) {
      return choices[idx];
    }
    return choices[0];
  }

  /**
   * 提示输入规则条件
   */
  private async promptConditions(): Promise<RuleCondition[]> {
    const conditions: RuleCondition[] = [];
    console.log('\n--- 添加条件 (输入空行结束) ---');

    while (true) {
      const name = await this.prompt('条件名称: ');
      if (!name) break;

      const typeAnswer = await this.promptChoice('条件类型', ['boolean', 'count', 'time']);
      const condition: RuleCondition = {
        name,
        type: typeAnswer as 'boolean' | 'count' | 'time'
      };

      if (typeAnswer === 'count') {
        condition.value = await this.promptNumber('  数值: ', 1);
      } else if (typeAnswer === 'time') {
        condition.value = await this.prompt('  时间值: ');
      }

      conditions.push(condition);
    }

    return conditions;
  }

  /**
   * 列出所有规则
   */
  public listRules(): void {
    if (this.rules.length === 0) {
      console.log('暂无规则配置');
      return;
    }

    console.log(`\n共 ${this.rules.length} 条规则:\n`);
    this.rules.forEach((rule, idx) => {
      console.log(`${idx + 1}. [${rule.rule_type}] ${rule.rule_id}`);
      console.log(`   ${rule.description}`);
      console.log(`   严重程度: ${rule.severity}`);
      console.log(`   条件: ${rule.conditions.map(c => c.name).join(', ')}`);
      console.log('');
    });
  }

  /**
   * 获取规则
   */
  public getRule(ruleId: string): Rule | undefined {
    return this.rules.find(r => r.rule_id === ruleId);
  }

  /**
   * 添加规则
   */
  public async addRule(): Promise<Rule> {
    console.log('\n=== 添加新规则 ===\n');

    const ruleId = await this.prompt('规则 ID: ');
    if (!ruleId) {
      throw new Error('规则 ID 不能为空');
    }

    if (this.rules.some(r => r.rule_id === ruleId)) {
      throw new Error(`规则 ID "${ruleId}" 已存在`);
    }

    const ruleType = await this.promptChoice('规则类型', [
      'mutual_exclusion',
      'implication',
      'cardinality',
      'time_window'
    ]);

    const description = await this.prompt('规则描述: ');
    const severity = await this.promptNumber('严重程度 (1-5): ', 3);
    const conditions = await this.promptConditions();

    const rule: Rule = {
      rule_id: ruleId,
      rule_type: ruleType,
      description: description || '',
      severity: Math.max(1, Math.min(5, severity)),
      conditions
    };

    this.rules.push(rule);

    if (this.autoSave) {
      this.saveRules();
      console.log(`\n规则 "${ruleId}" 已添加并保存`);
    } else {
      console.log(`\n规则 "${ruleId}" 已添加 (未保存)`);
    }

    return rule;
  }

  /**
   * 编辑规则
   */
  public async editRule(ruleId: string): Promise<Rule | undefined> {
    const rule = this.getRule(ruleId);
    if (!rule) {
      console.log(`未找到规则: ${ruleId}`);
      return undefined;
    }

    console.log(`\n=== 编辑规则: ${ruleId} ===\n`);
    console.log('直接回车保留原值\n');

    const description = await this.prompt(`规则描述 [${rule.description}]: `);
    if (description) {
      rule.description = description;
    }

    const severityStr = await this.prompt(`严重程度 (1-5) [${rule.severity}]: `);
    if (severityStr) {
      const severity = parseInt(severityStr, 10);
      if (!isNaN(severity)) {
        rule.severity = Math.max(1, Math.min(5, severity));
      }
    }

    console.log('\n--- 编辑条件 ---');
    console.log('输入 "done" 完成编辑条件');
    console.log('输入 "add" 添加新条件\n');

    const newConditions: RuleCondition[] = [];
    for (const cond of rule.conditions) {
      console.log(`\n条件: ${cond.name} (${cond.type})`);
      const action = await this.prompt('操作 (keep/delete): ');
      if (action.toLowerCase() === 'keep') {
        newConditions.push(cond);
      }
    }

    while (true) {
      const action = await this.prompt('\n添加条件? (yes/no): ');
      if (action.toLowerCase() !== 'yes' && action.toLowerCase() !== 'y') {
        break;
      }
      const name = await this.prompt('  条件名称: ');
      if (!name) break;

      const typeAnswer = await this.promptChoice('  条件类型', ['boolean', 'count', 'time']);
      const condition: RuleCondition = {
        name,
        type: typeAnswer as 'boolean' | 'count' | 'time'
      };
      newConditions.push(condition);
    }

    rule.conditions = newConditions;

    if (this.autoSave) {
      this.saveRules();
      console.log(`\n规则 "${ruleId}" 已更新并保存`);
    } else {
      console.log(`\n规则 "${ruleId}" 已更新 (未保存)`);
    }

    return rule;
  }

  /**
   * 删除规则
   */
  public removeRule(ruleId: string): boolean {
    const idx = this.rules.findIndex(r => r.rule_id === ruleId);
    if (idx === -1) {
      console.log(`未找到规则: ${ruleId}`);
      return false;
    }

    this.rules.splice(idx, 1);

    if (this.autoSave) {
      this.saveRules();
      console.log(`规则 "${ruleId}" 已删除`);
    } else {
      console.log(`规则 "${ruleId}" 已删除 (未保存)`);
    }

    return true;
  }

  /**
   * 保存规则
   */
  public save(): void {
    this.saveRules();
    console.log('规则已保存');
  }

  /**
   * 获取所有规则
   */
  public getAllRules(): Rule[] {
    return [...this.rules];
  }

  /**
   * 验证规则配置
   */
  public validateRuleConfig(rule: Rule): string[] {
    const errors: string[] = [];

    if (!rule.rule_id) {
      errors.push('rule_id 不能为空');
    }
    if (!rule.rule_type) {
      errors.push('rule_type 不能为空');
    }
    if (rule.severity < 1 || rule.severity > 5) {
      errors.push('severity 必须在 1-5 之间');
    }
    if (!rule.conditions || rule.conditions.length === 0) {
      errors.push('conditions 不能为空');
    }

    // 类型特定验证
    if (rule.rule_type === 'mutual_exclusion' && rule.conditions.length !== 2) {
      errors.push('互斥规则必须正好有 2 个条件');
    }
    if (rule.rule_type === 'implication' && rule.conditions.length < 2) {
      errors.push('蕴含规则至少需要 2 个条件');
    }

    return errors;
  }
}

/**
 * 交互式规则编辑器入口
 */
export async function interactiveRuleEditor(rulesFilePath: string): Promise<void> {
  const manager = new RuleConfigManager(rulesFilePath);

  console.log('='.repeat(50));
  console.log('医保申诉规则配置编辑器');
  console.log('='.repeat(50));
  console.log('\n命令: list, add, edit, remove, save, exit');

  while (true) {
    const rl = manager['createInterface']();
    const command = await manager['prompt']('\n请输入命令: ');
    rl.close();

    const cmd = command.toLowerCase().trim();

    switch (cmd) {
      case 'list':
      case 'ls':
        manager.listRules();
        break;

      case 'add':
      case 'new':
        try {
          await manager.addRule();
        } catch (e) {
          console.error('添加规则失败:', e instanceof Error ? e.message : e);
        }
        break;

      case 'edit':
      case 'update': {
        const ruleId = await manager['prompt']('请输入要编辑的规则 ID: ');
        try {
          await manager.editRule(ruleId.trim());
        } catch (e) {
          console.error('编辑规则失败:', e instanceof Error ? e.message : e);
        }
        break;
      }

      case 'remove':
      case 'delete':
      case 'rm': {
        const ruleId = await manager['prompt']('请输入要删除的规则 ID: ');
        manager.removeRule(ruleId.trim());
        break;
      }

      case 'save':
        manager.save();
        break;

      case 'exit':
      case 'quit':
      case 'q':
        console.log('再见!');
        return;

      default:
        console.log('未知命令，可选命令: list, add, edit, remove, save, exit');
    }
  }
}
