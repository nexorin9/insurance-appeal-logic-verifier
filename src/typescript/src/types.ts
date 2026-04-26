/**
 * TypeScript 类型定义 - 医保申诉材料逻辑一致性 CP-SAT 校验器
 */

/**
 * 申诉记录接口
 */
export interface AppealRecord {
  appeal_id: string;
  patient_id: string;
  diagnosis: string;
  procedures: string[];
  drugs: string[];
  dates: [string | null, string | null];
  total_amount: number;
}

/**
 * 规则接口
 */
export interface Rule {
  rule_id: string;
  rule_type: 'mutual_exclusion' | 'implication' | 'cardinality' | 'time_window' | string;
  description: string;
  severity: number;
  conditions: RuleCondition[];
}

/**
 * 规则条件接口
 */
export interface RuleCondition {
  name: string;
  type: 'boolean' | 'count' | 'time';
  value?: any;
  related_conditions?: string[];
}

/**
 * 冲突接口
 */
export interface Violation {
  rule_id: string;
  appeal_id: string;
  violated_conditions: string[];
  explanation: string;
  severity: number;
}

/**
 * 求解器统计接口
 */
export interface SolverStats {
  solve_time_ms: number;
  status: 'SAT' | 'UNSAT' | 'UNKNOWN' | 'TIMEOUT';
  num_variables: number;
  num_constraints: number;
}

/**
 * 冲突摘要接口
 */
export interface ConflictSummary {
  total: number;
  by_rule_type: Record<string, number>;
  by_severity: Record<number, number>;
}

/**
 * 冲突检测结果接口
 */
export interface ConflictDetectionResult {
  conflicts: Violation[];
  summary: ConflictSummary;
  solver_stats: SolverStats;
  timestamp: string;
}

/**
 * CLI 参数接口
 */
export interface CLIArgs {
  appeals: string;
  rules: string;
  output: string;
  format: 'json' | 'html' | 'console';
  pythonPath: string;
  mockLlm: boolean;
  verbose: boolean;
  debug: boolean;
  timeout: number;
}

/**
 * 运行选项接口
 */
export interface RunOptions {
  timeout?: number;
  mockLlm?: boolean;
}

/**
 * 文件类型检测结果
 */
export type FileType = 'csv' | 'json' | 'excel';