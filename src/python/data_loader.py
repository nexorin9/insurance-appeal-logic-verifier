"""数据加载器模块

支持从 CSV、JSON、Excel 文件加载申诉数据和规则数据。
"""

import csv
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import pandas as pd

from rules_model import Ruleset, Rule, MutualExclusionRule, ImplicationRule, CardinalityRule, TimeWindowRule


class DataLoadError(Exception):
    """数据加载异常"""
    pass


def load_appeals_csv(path: str) -> List[Dict[str, Any]]:
    """从 CSV 文件加载申诉数据

    Args:
        path: CSV 文件路径

    Returns:
        申诉记录列表

    Raises:
        DataLoadError: 文件不存在或解析错误
    """
    try:
        df = pd.read_csv(path)
        # 重命名列为下划线格式以匹配 Python 命名习惯
        column_mapping = {
            'appeal_id': 'appeal_id',
            'patient_id': 'patient_id',
            'diagnosis': 'diagnosis',
            'procedures': 'procedures',
            'drugs': 'drugs',
            'dates': 'dates',
            'total_amount': 'total_amount'
        }
        # 如果列名是驼峰或空格分隔，尝试标准化
        df.columns = [c.strip().lower().replace(' ', '_').replace('-', '_') for c in df.columns]
        records = df.to_dict('records')
        # 处理 procedures 和 drugs 列（可能是分号分隔的字符串）
        for record in records:
            if 'procedures' in record and isinstance(record['procedures'], str):
                record['procedures'] = [p.strip() for p in record['procedures'].split(';') if p.strip()]
            else:
                record['procedures'] = record.get('procedures', [])
            if 'drugs' in record and isinstance(record['drugs'], str):
                record['drugs'] = [d.strip() for d in record['drugs'].split(';') if d.strip()]
            else:
                record['drugs'] = record.get('drugs', [])
            if 'dates' in record and isinstance(record['dates'], str):
                record['dates'] = [d.strip() for d in record['dates'].split(';') if d.strip()]
            else:
                record['dates'] = record.get('dates', [])
            if 'total_amount' not in record:
                record['total_amount'] = 0.0
            else:
                try:
                    record['total_amount'] = float(record['total_amount'])
                except (ValueError, TypeError):
                    record['total_amount'] = 0.0
        return records
    except FileNotFoundError:
        raise DataLoadError(f"文件不存在: {path}")
    except Exception as e:
        raise DataLoadError(f"解析 CSV 文件失败: {path}, 错误: {str(e)}")


def load_appeals_json(path: str) -> List[Dict[str, Any]]:
    """从 JSON 文件加载申诉数据

    Args:
        path: JSON 文件路径

    Returns:
        申诉记录列表

    Raises:
        DataLoadError: 文件不存在或解析错误
    """
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, list):
            records = data
        elif isinstance(data, dict) and 'appeals' in data:
            records = data['appeals']
        else:
            raise DataLoadError(f"JSON 格式错误，期望 list 或 {{'appeals': [...]}}: {path}")
        # 确保每条记录有必需的字段
        for record in records:
            if 'procedures' not in record:
                record['procedures'] = []
            if 'drugs' not in record:
                record['drugs'] = []
            if 'dates' not in record:
                record['dates'] = []
            if 'total_amount' not in record:
                record['total_amount'] = 0.0
        return records
    except FileNotFoundError:
        raise DataLoadError(f"文件不存在: {path}")
    except json.JSONDecodeError as e:
        raise DataLoadError(f"JSON 解析错误: {path}, 错误: {str(e)}")
    except Exception as e:
        raise DataLoadError(f"加载 JSON 文件失败: {path}, 错误: {str(e)}")


def load_appeals_excel(path: str) -> List[Dict[str, Any]]:
    """从 Excel 文件加载申诉数据

    Args:
        path: Excel 文件路径

    Returns:
        申诉记录列表

    Raises:
        DataLoadError: 文件不存在或解析错误
    """
    try:
        df = pd.read_excel(path)
        df.columns = [c.strip().lower().replace(' ', '_').replace('-', '_') for c in df.columns]
        records = df.to_dict('records')
        for record in records:
            if 'procedures' in record and isinstance(record['procedures'], str):
                record['procedures'] = [p.strip() for p in record['procedures'].split(';') if p.strip()]
            else:
                record['procedures'] = record.get('procedures', [])
            if 'drugs' in record and isinstance(record['drugs'], str):
                record['drugs'] = [d.strip() for d in record['drugs'].split(';') if d.strip()]
            else:
                record['drugs'] = record.get('drugs', [])
            if 'dates' in record and isinstance(record['dates'], str):
                record['dates'] = [d.strip() for d in record['dates'].split(';') if d.strip()]
            else:
                record['dates'] = record.get('dates', [])
            if 'total_amount' not in record:
                record['total_amount'] = 0.0
            else:
                try:
                    record['total_amount'] = float(record['total_amount'])
                except (ValueError, TypeError):
                    record['total_amount'] = 0.0
        return records
    except FileNotFoundError:
        raise DataLoadError(f"文件不存在: {path}")
    except Exception as e:
        raise DataLoadError(f"解析 Excel 文件失败: {path}, 错误: {str(e)}")


def load_rules_json(path: str) -> Ruleset:
    """从 JSON 文件加载规则数据

    Args:
        path: JSON 文件路径

    Returns:
        规则集对象

    Raises:
        DataLoadError: 文件不存在或解析错误
    """
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        # 支持直接传入 list 或 {"rules": [...]} 格式
        if isinstance(data, list):
            return Ruleset.from_dict({"rules": data})
        else:
            return Ruleset.from_dict(data)
    except FileNotFoundError:
        raise DataLoadError(f"文件不存在: {path}")
    except json.JSONDecodeError as e:
        raise DataLoadError(f"JSON 解析错误: {path}, 错误: {str(e)}")
    except Exception as e:
        raise DataLoadError(f"加载规则文件失败: {path}, 错误: {str(e)}")


class DataLoaderFacade:
    """数据加载器统一入口

    根据文件扩展名自动路由到相应的加载器。
    """

    @staticmethod
    def load_appeals(path: str) -> List[Dict[str, Any]]:
        """加载申诉数据

        根据文件扩展名自动选择加载器。

        Args:
            path: 数据文件路径

        Returns:
            申诉记录列表

        Raises:
            DataLoadError: 不支持的文件格式或加载失败
        """
        p = Path(path)
        suffix = p.suffix.lower()

        if suffix == '.csv':
            return load_appeals_csv(path)
        elif suffix == '.json':
            return load_appeals_json(path)
        elif suffix in ['.xls', '.xlsx']:
            return load_appeals_excel(path)
        else:
            raise DataLoadError(f"不支持的申诉文件格式: {suffix}，支持的格式: .csv, .json, .xls, .xlsx")

    @staticmethod
    def load_rules(path: str) -> Ruleset:
        """加载规则数据

        目前仅支持 JSON 格式。

        Args:
            path: 规则文件路径

        Returns:
            规则集对象

        Raises:
            DataLoadError: 不支持的文件格式或加载失败
        """
        p = Path(path)
        suffix = p.suffix.lower()

        if suffix == '.json':
            return load_rules_json(path)
        else:
            raise DataLoadError(f"不支持的规则文件格式: {suffix}，仅支持 .json")

    @staticmethod
    def detect_file_type(path: str) -> str:
        """检测文件类型

        Args:
            path: 文件路径

        Returns:
            文件类型: 'csv', 'json', 'excel', 'unknown'
        """
        p = Path(path)
        suffix = p.suffix.lower()

        if suffix == '.csv':
            return 'csv'
        elif suffix == '.json':
            return 'json'
        elif suffix in ['.xls', '.xlsx']:
            return 'excel'
        else:
            return 'unknown'
