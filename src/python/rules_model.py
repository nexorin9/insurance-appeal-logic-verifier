"""医保规则数据模型

定义医保申诉规则的数据模型，包括互斥规则、蕴含规则、数量限制规则、时间窗口规则。
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum


class RuleType(Enum):
    """规则类型枚举"""
    MUTUAL_EXCLUSION = "mutual_exclusion"
    IMPLICATION = "implication"
    CARDINALITY = "cardinality"
    TIME_WINDOW = "time_window"


@dataclass
class Rule:
    """规则基类"""
    rule_id: str = ""
    rule_type: str = ""
    description: str = ""
    severity: int = 3
    conditions: List[str] = field(default_factory=list)

    def validate(self) -> List[str]:
        """验证规则配置是否合法，返回错误列表"""
        errors = []
        if not self.rule_id:
            errors.append("rule_id 不能为空")
        if not self.rule_type:
            errors.append("rule_type 不能为空")
        if self.severity < 1 or self.severity > 5:
            errors.append("severity 必须在 1-5 之间")
        if not self.conditions:
            errors.append("conditions 不能为空")
        return errors


@dataclass
class MutualExclusionRule(Rule):
    """互斥规则：两个条件不能同时为真

    例如：抗菌药物和抗病毒药物不能同时使用
    """
    rule_type: str = "mutual_exclusion"

    def validate(self) -> List[str]:
        """验证互斥规则配置"""
        errors = super().validate()
        if len(self.conditions) != 2:
            errors.append("互斥规则必须正好有 2 个条件")
        return errors


@dataclass
class ImplicationRule(Rule):
    """蕴含规则：条件A为真则条件B必须为真

    例如：如果使用了造影剂，则必须进行肾功能检查
    """
    rule_type: str = "implication"

    def validate(self) -> List[str]:
        """验证蕴含规则配置"""
        errors = super().validate()
        if len(self.conditions) < 2:
            errors.append("蕴含规则至少需要 2 个条件")
        return errors


@dataclass
class CardinalityRule(Rule):
    """数量限制规则：某类操作不超过N次

    例如：同一患者同一种药品处方不超过 3 次/周
    """
    rule_type: str = "cardinality"
    max_count: int = 1
    time_unit: str = "week"  # week, month, year, total

    def validate(self) -> List[str]:
        """验证数量限制规则配置"""
        errors = super().validate()
        if self.max_count < 1:
            errors.append("max_count 必须大于等于 1")
        if self.time_unit not in ["week", "month", "year", "total"]:
            errors.append("time_unit 必须是 week/month/year/total 之一")
        return errors


@dataclass
class TimeWindowRule(Rule):
    """时间窗口规则：某操作在时间窗口内必须完成

    例如：手术前 30 分钟内必须完成抗生素预防性给药
    """
    rule_type: str = "time_window"
    time_window_minutes: int = 30
    required_condition: str = ""
    window_conditions: List[str] = field(default_factory=list)

    def validate(self) -> List[str]:
        """验证时间窗口规则配置"""
        errors = super().validate()
        if self.time_window_minutes <= 0:
            errors.append("time_window_minutes 必须大于 0")
        if not self.required_condition:
            errors.append("required_condition 不能为空")
        return errors


class Ruleset:
    """规则集管理类

    管理所有医保规则，提供添加、获取、验证规则的方法。
    """

    def __init__(self):
        self._rules: Dict[str, Rule] = {}
        self._rules_by_type: Dict[str, List[Rule]] = {
            "mutual_exclusion": [],
            "implication": [],
            "cardinality": [],
            "time_window": []
        }

    def add_rule(self, rule: Rule) -> None:
        """添加规则到规则集"""
        self._rules[rule.rule_id] = rule
        self._rules_by_type[rule.rule_type].append(rule)

    def get_rule(self, rule_id: str) -> Optional[Rule]:
        """根据 rule_id 获取规则"""
        return self._rules.get(rule_id)

    def get_rules_by_type(self, rule_type: str) -> List[Rule]:
        """根据规则类型获取所有规则"""
        return self._rules_by_type.get(rule_type, [])

    def get_all_rules(self) -> List[Rule]:
        """获取所有规则"""
        return list(self._rules.values())

    def validate(self) -> Dict[str, List[str]]:
        """验证所有规则配置，返回所有错误"""
        all_errors = {}
        for rule_id, rule in self._rules.items():
            errors = rule.validate()
            if errors:
                all_errors[rule_id] = errors
        return all_errors

    def get_statistics(self) -> Dict[str, Any]:
        """获取规则集统计信息"""
        stats = {
            "total_rules": len(self._rules),
            "by_type": {}
        }
        for rule_type, rules in self._rules_by_type.items():
            stats["by_type"][rule_type] = len(rules)
        return stats

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Ruleset":
        """从字典数据创建规则集"""
        ruleset = Ruleset()

        rules_data = data.get("rules", [])
        for rule_data in rules_data:
            rule_type = rule_data.get("rule_type", "")
            rule_id = rule_data.get("rule_id", "")
            description = rule_data.get("description", "")
            severity = rule_data.get("severity", 3)
            conditions = rule_data.get("conditions", [])

            if rule_type == "mutual_exclusion":
                rule = MutualExclusionRule(
                    rule_id=rule_id,
                    description=description,
                    severity=severity,
                    conditions=conditions
                )
            elif rule_type == "implication":
                rule = ImplicationRule(
                    rule_id=rule_id,
                    description=description,
                    severity=severity,
                    conditions=conditions
                )
            elif rule_type == "cardinality":
                rule = CardinalityRule(
                    rule_id=rule_id,
                    description=description,
                    severity=severity,
                    conditions=conditions,
                    max_count=rule_data.get("max_count", 1),
                    time_unit=rule_data.get("time_unit", "week")
                )
            elif rule_type == "time_window":
                rule = TimeWindowRule(
                    rule_id=rule_id,
                    description=description,
                    severity=severity,
                    conditions=conditions,
                    time_window_minutes=rule_data.get("time_window_minutes", 30),
                    required_condition=rule_data.get("required_condition", ""),
                    window_conditions=rule_data.get("window_conditions", [])
                )
            else:
                # 通用规则类型
                rule = Rule(
                    rule_id=rule_id,
                    rule_type=rule_type,
                    description=description,
                    severity=severity,
                    conditions=conditions
                )

            ruleset.add_rule(rule)

        return ruleset