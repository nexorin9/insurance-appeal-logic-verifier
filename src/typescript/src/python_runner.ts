/**
 * Python 进程调用模块 - 在 TypeScript 中调用 Python 脚本并解析结果
 */

import { spawn } from 'child_process';
import * as fs from 'fs';
import * as path from 'path';
import * as os from 'os';
import { CLIArgs, ConflictDetectionResult, Violation, ConflictSummary, SolverStats } from './types';

export interface RunOptions {
  timeout?: number;
  mockLlm?: boolean;
}

/**
 * 运行 Python 检测
 */
export async function runPythonDetection(
  appealsPath: string,
  rulesPath: string,
  options: RunOptions
): Promise<ConflictDetectionResult> {
  return new Promise((resolve, reject) => {
    // 使用 Windows 兼容的临时目录
    const tmpDir = os.tmpdir();
    const resultDir = path.join(tmpDir, 'detection_result.json');  // Python creates dir named this

    // 构建 Python 命令参数 - 直接运行 main.py 不使用 -m 模块方式
    const projectRoot = path.dirname(getProjectRoot()); // goes up from src/ to project root
    const args: string[] = [
      path.join(projectRoot, 'src', 'python', 'main.py'),
      '--appeals', appealsPath,
      '--rules', rulesPath,
      '--output', resultDir,
      '--format', 'json'
    ];

    if (options.mockLlm) {
      args.push('--mock-llm');
    }

    if (options.timeout) {
      args.push('--timeout', String(options.timeout));
    }

    // 使用 python 或 python3
    const pythonCmd = 'python';

    // 清理之前的结果目录
    if (fs.existsSync(resultDir)) {
      fs.rmSync(resultDir, { recursive: true });
    }

    const proc = spawn(pythonCmd, args, {
      cwd: projectRoot,
      env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONPATH: projectRoot }
    });

    let stdout = '';
    let stderr = '';

    proc.stdout.on('data', (data) => {
      stdout += data.toString();
    });

    proc.stderr.on('data', (data) => {
      stderr += data.toString();
    });

    const timeoutMs = (options.timeout || 30) * 1000 + 5000;
    const timer = setTimeout(() => {
      proc.kill();
      reject(new Error(`Python 进程超时 (${options.timeout || 30}s)`));
    }, timeoutMs);

    proc.on('close', (code) => {
      clearTimeout(timer);

      // Python creates a directory at output path with conflicts.json inside
      const conflictsFile = path.join(resultDir, 'conflicts.json');

      if (code !== 0) {
        // 如果 conflicts.json 已生成，尝试读取
        if (fs.existsSync(conflictsFile)) {
          try {
            const result = JSON.parse(fs.readFileSync(conflictsFile, 'utf-8'));
            resolve(result);
            return;
          } catch {
            // ignore
          }
        }
        reject(new Error(`Python 进程退出码 ${code}: ${stderr}`));
        return;
      }

      // 尝试从 stdout 解析 JSON
      try {
        const result = parsePythonOutput(stdout);
        resolve(result);
      } catch (e) {
        // 尝试从文件读取
        if (fs.existsSync(conflictsFile)) {
          try {
            const result = JSON.parse(fs.readFileSync(conflictsFile, 'utf-8'));
            resolve(result);
          } catch {
            reject(new Error(`无法解析 Python 输出: ${stdout}`));
          }
        } else {
          reject(new Error(`无法解析 Python 输出: ${stdout}`));
        }
      }
    });
  });
}

/**
 * 解析 Python 输出
 */
export function parsePythonOutput(stdout: string): ConflictDetectionResult {
  // 尝试提取 JSON 部分
  const jsonMatch = stdout.match(/\{[\s\S]*\}/);
  if (jsonMatch) {
    return JSON.parse(jsonMatch[0]);
  }
  throw new Error('No JSON found in output');
}

/**
 * 获取 Python 路径
 */
export function getPythonPath(args: CLIArgs): string {
  return args.pythonPath || 'python';
}

/**
 * 获取项目根目录
 */
function getProjectRoot(): string {
  // 方式1：从当前脚本文件的目录向上查找 package.json
  let dir = path.dirname(__filename);
  while (dir !== os.homedir() && dir !== path.parse(dir).root) {
    if (fs.existsSync(path.join(dir, 'package.json'))) {
      const projectRoot = path.dirname(dir);
      return projectRoot;
    }
    dir = path.dirname(dir);
  }

  // 方式2：从当前工作目录向上查找
  dir = process.cwd();
  while (dir !== os.homedir() && dir !== path.parse(dir).root) {
    if (fs.existsSync(path.join(dir, 'package.json'))) {
      return dir;
    }
    dir = path.dirname(dir);
  }
  return process.cwd();
}

/**
 * 写入临时文件
 */
export function writeTempFiles(
  appeals: any[],
  rules: any[]
): { appealsPath: string; rulesPath: string } {
  const tmpDir = os.tmpdir();
  const appealsPath = path.join(tmpDir, `appeals_${Date.now()}.json`);
  const rulesPath = path.join(tmpDir, `rules_${Date.now()}.json`);

  fs.writeFileSync(appealsPath, JSON.stringify(appeals, null, 2), 'utf-8');
  fs.writeFileSync(rulesPath, JSON.stringify(rules, null, 2), 'utf-8');

  return { appealsPath, rulesPath };
}

/**
 * 处理 Python 错误
 */
export function handlePythonError(error: Error): void {
  console.error('Python 进程错误:', error.message);
}
