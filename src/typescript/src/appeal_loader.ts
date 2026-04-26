/**
 * TypeScript 数据加载器 - 医保申诉材料逻辑一致性 CP-SAT 校验器
 */

import { parse } from 'csv-parse/sync';
import * as fs from 'fs';
import * as path from 'path';
import { AppealRecord, Rule, FileType } from './types';

/**
 * 文件类型检测
 */
export function detectFileType(filePath: string): FileType {
  const ext = path.extname(filePath).toLowerCase();
  if (ext === '.csv') return 'csv';
  if (ext === '.json') return 'json';
  if (ext === '.xlsx' || ext === '.xls') return 'excel';
  throw new Error(`Unsupported file type: ${ext}`);
}

/**
 * 验证申诉记录格式
 */
export function validateAppealRecord(record: any): AppealRecord {
  if (!record.appeal_id) throw new Error('Missing appeal_id');
  if (!record.patient_id) throw new Error('Missing patient_id');

  return {
    appeal_id: String(record.appeal_id),
    patient_id: String(record.patient_id),
    diagnosis: record.diagnosis || '',
    procedures: Array.isArray(record.procedures) ? record.procedures : [],
    drugs: Array.isArray(record.drugs) ? record.drugs : [],
    dates: [
      record.start_date || record.dates?.[0] || null,
      record.end_date || record.dates?.[1] || null
    ],
    total_amount: parseFloat(String(record.total_amount || '0'))
  };
}

/**
 * 从 CSV 文件加载申诉数据
 */
export async function loadAppealsFromCSV(filePath: string): Promise<AppealRecord[]> {
  const content = fs.readFileSync(filePath, 'utf-8');
  const records = parse(content, {
    columns: true,
    skip_empty_lines: true,
    trim: true
  });
  return records.map(validateAppealRecord);
}

/**
 * 从 JSON 文件加载申诉数据
 */
export async function loadAppealsFromJSON(filePath: string): Promise<AppealRecord[]> {
  const content = fs.readFileSync(filePath, 'utf-8');
  const data = JSON.parse(content);
  const records = Array.isArray(data) ? data : data.appeals || [];
  return records.map(validateAppealRecord);
}

/**
 * 从 Excel 文件加载申诉数据
 */
export async function loadAppealsFromExcel(filePath: string): Promise<AppealRecord[]> {
  // exceljs is a runtime dependency, use dynamic import
  const ExcelJS = await import('exceljs');
  const workbook = new ExcelJS.Workbook();
  await workbook.xlsx.readFile(filePath);

  const worksheet = workbook.getWorksheet(1);
  if (!worksheet) return [];
  const records: AppealRecord[] = [];
  const rows = worksheet.getRows(1, worksheet.actualRowCount);

  if (!rows || rows.length < 2) return [];

  // First row is header
  const headerRow = rows[1];
  if (!headerRow) return [];

  const headers = headerRow.values as string[];

  // Map header indices to field names
  const headerMap: Record<string, number> = {};
  headers.forEach((h, i) => {
    if (h) headerMap[h.toString().toLowerCase()] = i;
  });

  // Data rows start from row 2
  for (let i = 2; i <= rows.length; i++) {
    const row = rows[i];
    if (!row) continue;

    const values = row.values as (string | number | undefined)[];
    const record: any = {};

    if (headerMap['appeal_id'] !== undefined) record.appeal_id = values[headerMap['appeal_id']];
    if (headerMap['patient_id'] !== undefined) record.patient_id = values[headerMap['patient_id']];
    if (headerMap['diagnosis'] !== undefined) record.diagnosis = values[headerMap['diagnosis']];
    if (headerMap['procedures'] !== undefined) {
      const procedures = values[headerMap['procedures']];
      record.procedures = typeof procedures === 'string' ? procedures.split(';').map((s: string) => s.trim()) : [];
    }
    if (headerMap['drugs'] !== undefined) {
      const drugs = values[headerMap['drugs']];
      record.drugs = typeof drugs === 'string' ? drugs.split(';').map((s: string) => s.trim()) : [];
    }
    if (headerMap['dates'] !== undefined) {
      const dates = values[headerMap['dates']];
      record.dates = typeof dates === 'string' ? dates.split(';').map((s: string) => s.trim()) : [];
    }
    if (headerMap['total_amount'] !== undefined) record.total_amount = values[headerMap['total_amount']];

    try {
      records.push(validateAppealRecord(record));
    } catch (e) {
      // Skip invalid records
    }
  }

  return records;
}

/**
 * 从 JSON 文件加载规则数据
 */
export async function loadRulesFromJSON(filePath: string): Promise<Rule[]> {
  const content = fs.readFileSync(filePath, 'utf-8');
  const data = JSON.parse(content);
  const rules = Array.isArray(data) ? data : data.rules || [];
  return rules.map((r: any) => ({
    rule_id: String(r.rule_id),
    rule_type: r.rule_type || 'unknown',
    description: r.description || '',
    severity: parseInt(String(r.severity || '1')),
    conditions: r.conditions || []
  }));
}

/**
 * 统一加载入口
 */
export async function loadAll(
  appealsPath: string,
  rulesPath: string
): Promise<{ appeals: AppealRecord[]; rules: Rule[] }> {
  const [appealsFileType, rulesFileType] = [appealsPath, rulesPath].map(detectFileType);

  let appeals: AppealRecord[];
  switch (appealsFileType) {
    case 'csv':
      appeals = await loadAppealsFromCSV(appealsPath);
      break;
    case 'json':
      appeals = await loadAppealsFromJSON(appealsPath);
      break;
    case 'excel':
      appeals = await loadAppealsFromExcel(appealsPath);
      break;
  }

  const rules = await loadRulesFromJSON(rulesPath);

  return { appeals, rules };
}