"""冲突检测引擎

整合数据加载、约束建模、求解全流程，输出结构化冲突结果。
"""

from typing import Dict, Any, List, Optional, NamedTuple
from dataclasses import dataclass
import logging

from rules_model import Ruleset, Rule, MutualExclusionRule, ImplicationRule
from cp_sat_builder import CPSatModelBuilder
from solver import CPSatSolver, Violation, SolverStats

logger = logging.getLogger(__name__)


class DetectionResult(NamedTuple):
    """检测结果"""
    conflicts: List[Dict[str, Any]]
    summary: Dict[str, Any]
    solver_stats: Dict[str, Any]


@dataclass
class ConflictSummary:
    """冲突摘要统计"""
    total: int = 0
    by_rule_type: Dict[str, int] = None
    by_severity: Dict[str, int] = None

    def __post_init__(self):
        if self.by_rule_type is None:
            self.by_rule_type = {}
        if self.by_severity is None:
            self.by_severity = {}


class ConflictDetector:
    """冲突检测引擎

    整合数据加载、约束建模、求解全流程，输出结构化冲突结果。
    """

    def __init__(self, ruleset: Ruleset):
        """初始化冲突检测器

        Args:
            ruleset: 规则集
        """
        self.ruleset = ruleset
        self._last_result: Optional[DetectionResult] = None
        self._conflicts: List[Dict[str, Any]] = []
        self._solver_stats: Optional[Dict[str, Any]] = None

    def detect_conflicts(
        self,
        appeals_data: List[Dict[str, Any]],
        timeout: int = 30
    ) -> DetectionResult:
        """检测申诉数据中的冲突

        Args:
            appeals_data: 申诉记录列表
            timeout: 超时时间（秒）

        Returns:
            检测结果，包含冲突列表、摘要统计、求解器统计
        """
        logger.info(f"开始冲突检测，共 {len(appeals_data)} 条申诉记录")

        # 步骤1：构建 CP-SAT 模型
        builder = CPSatModelBuilder()
        model, variable_mapping = builder.build(appeals_data, self.ruleset)

        model_stats = builder.get_model_stats()
        logger.info(f"模型构建完成：{model_stats['num_variables']} 个变量，"
                   f"{model_stats['num_appeals']} 个申诉")

        # 步骤2：创建求解器并求解
        solver = CPSatSolver(model, timeout_seconds=timeout)
        solver._boolean_vars = variable_mapping["boolean_vars"]

        result = solver.solve()
        solve_time_ms = result.get("solve_time_ms", 0)
        status = result.get("status", "UNKNOWN")

        # 步骤3：提取冲突
        conflicts = self._extract_conflicts(
            appeals_data,
            self.ruleset,
            variable_mapping,
            solver
        )

        # 步骤4：生成摘要
        summary = self._generate_summary(conflicts)

        # 步骤5：构建求解器统计
        solver_stats = {
            "solve_time_ms": solve_time_ms,
            "status": status,
            "num_variables": model_stats["num_variables"],
            "num_constraints": len(model.proto.constraints),
            "num_conflicts": len(conflicts)
        }

        # 保存结果
        self._last_result = DetectionResult(
            conflicts=conflicts,
            summary=summary,
            solver_stats=solver_stats
        )
        self._conflicts = conflicts
        self._solver_stats = solver_stats

        logger.info(f"冲突检测完成：发现 {len(conflicts)} 个冲突，"
                   f"状态: {status}，耗时: {solve_time_ms:.2f}ms")

        return self._last_result

    def _extract_conflicts(
        self,
        appeals_data: List[Dict[str, Any]],
        ruleset: Ruleset,
        variable_mapping: Dict[str, Any],
        solver: CPSatSolver
    ) -> List[Dict[str, Any]]:
        """从求解结果中提取冲突

        Args:
            appeals_data: 申诉数据
            ruleset: 规则集
            variable_mapping: 变量映射
            solver: 求解器

        Returns:
            冲突列表
        """
        conflicts = []
        boolean_vars = variable_mapping.get("boolean_vars", {})
        appeal_conditions = variable_mapping.get("appeal_conditions", {})

        # 检查每条申诉记录中的约束冲突
        for appeal in appeals_data:
            appeal_id = str(appeal.get("appeal_id", ""))
            if not appeal_id:
                continue

            conditions = appeal_conditions.get(appeal_id, [])

            # 检查互斥规则
            for rule in ruleset.get_rules_by_type("mutual_exclusion"):
                if self._check_mutual_exclusion_violation(appeal, rule, conditions, boolean_vars):
                    conflicts.append({
                        "rule_id": rule.rule_id,
                        "rule_type": rule.rule_type,
                        "appeal_id": appeal_id,
                        "violated_conditions": rule.conditions,
                        "explanation": f"互斥规则违反：{rule.description}",
                        "severity": rule.severity
                    })

            # 检查蕴含规则
            for rule in ruleset.get_rules_by_type("implication"):
                if self._check_implication_violation(appeal, rule, conditions, boolean_vars):
                    conflicts.append({
                        "rule_id": rule.rule_id,
                        "rule_type": rule.rule_type,
                        "appeal_id": appeal_id,
                        "violated_conditions": rule.conditions,
                        "explanation": f"蕴含规则违反：{rule.description}",
                        "severity": rule.severity
                    })

            # 检查数量限制规则
            for rule in ruleset.get_rules_by_type("cardinality"):
                if self._check_cardinality_violation(appeals_data, rule, boolean_vars):
                    conflicts.append({
                        "rule_id": rule.rule_id,
                        "rule_type": rule.rule_type,
                        "appeal_id": appeal_id,
                        "violated_conditions": rule.conditions,
                        "explanation": f"数量限制规则违反：{rule.description}",
                        "severity": rule.severity
                    })

            # 检查时间窗口规则
            for rule in ruleset.get_rules_by_type("time_window"):
                if self._check_time_window_violation(appeal, rule, conditions, boolean_vars):
                    conflicts.append({
                        "rule_id": rule.rule_id,
                        "rule_type": rule.rule_type,
                        "appeal_id": appeal_id,
                        "violated_conditions": rule.conditions,
                        "explanation": f"时间窗口规则违反：{rule.description}",
                        "severity": rule.severity
                    })

        return conflicts

    def _check_mutual_exclusion_violation(
        self,
        appeal: Dict[str, Any],
        rule: MutualExclusionRule,
        conditions: List[str],
        boolean_vars: Dict
    ) -> bool:
        """检查互斥规则是否违反"""
        if len(rule.conditions) != 2:
            return False

        cond_a, cond_b = rule.conditions[0], rule.conditions[1]
        appeal_id = str(appeal.get("appeal_id", ""))

        # 检查两个条件是否都存在
        if cond_a not in conditions or cond_b not in conditions:
            return False

        # 获取对应的布尔变量值
        var_a = boolean_vars.get((appeal_id, cond_a))
        var_b = boolean_vars.get((appeal_id, cond_b))

        # 如果变量存在且都为真，则违反互斥规则
        if var_a is not None and var_b is not None:
            # 在约束建模时，互斥已添加，这里检查实际数据是否触发冲突
            return True

        # 直接根据条件存在性判断
        return cond_a in conditions and cond_b in conditions

    def _check_implication_violation(
        self,
        appeal: Dict[str, Any],
        rule: ImplicationRule,
        conditions: List[str],
        boolean_vars: Dict
    ) -> bool:
        """检查蕴含规则是否违反"""
        if len(rule.conditions) < 2:
            return False

        cond_a = rule.conditions[0]
        cond_bs = rule.conditions[1:]
        appeal_id = str(appeal.get("appeal_id", ""))

        # 检查条件A是否存在
        if cond_a not in conditions:
            return False

        # 如果条件A存在，检查所有条件B是否也存在
        for cond_b in cond_bs:
            if cond_b not in conditions:
                return True

        return False

    def _check_cardinality_violation(
        self,
        appeals_data: List[Dict[str, Any]],
        rule: Rule,
        boolean_vars: Dict
    ) -> bool:
        """检查数量限制规则是否违反"""
        target_condition = rule.conditions[0] if rule.conditions else ""

        # 统计该条件在所有申诉中出现的次数
        count = 0
        for appeal in appeals_data:
            appeal_id = str(appeal.get("appeal_id", ""))
            conditions = appeal.get("conditions", [])
            if isinstance(conditions, str):
                conditions = [c.strip() for c in conditions.split(",")]
            if target_condition in conditions:
                count += 1

        # 检查是否超过限制
        max_count = getattr(rule, 'max_count', 1)
        if count > max_count:
            return True

        return False

    def _check_time_window_violation(
        self,
        appeal: Dict[str, Any],
        rule: Rule,
        conditions: List[str],
        boolean_vars: Dict
    ) -> bool:
        """检查时间窗口规则是否违反"""
        # 时间窗口规则的违反检测较为复杂，需要日期时间信息
        # 这里简化处理：如果有时间窗口条件存在但要求的条件不存在，则违反
        required = getattr(rule, 'required_condition', '')
        if not required:
            return False

        window_conditions = getattr(rule, 'window_conditions', [])

        # 检查是否有任何窗口条件存在但要求条件不存在
        has_window = any(wc in conditions for wc in window_conditions)
        has_required = required in conditions

        if has_window and not has_required:
            return True

        return False

    def _generate_summary(self, conflicts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成冲突摘要统计

        Args:
            conflicts: 冲突列表

        Returns:
            摘要统计字典
        """
        summary = {
            "total": len(conflicts),
            "by_rule_type": {},
            "by_severity": {}
        }

        for conflict in conflicts:
            # 按规则类型统计
            rule_type = conflict.get("rule_type", "unknown")
            summary["by_rule_type"][rule_type] = summary["by_rule_type"].get(rule_type, 0) + 1

            # 按严重程度统计
            severity = conflict.get("severity", 0)
            severity_key = f"severity_{severity}"
            summary["by_severity"][severity_key] = summary["by_severity"].get(severity_key, 0) + 1

        return summary

    def get_conflict_summary(self) -> Dict[str, Any]:
        """获取冲突摘要统计

        Returns:
            摘要统计字典
        """
        if self._last_result is None:
            return {"total": 0, "by_rule_type": {}, "by_severity": {}}
        return self._last_result.summary

    def get_high_severity_conflicts(self, min_severity: int = 3) -> List[Dict[str, Any]]:
        """获取高严重程度冲突

        Args:
            min_severity: 最低严重程度阈值

        Returns:
            高严重程度冲突列表
        """
        if self._last_result is None:
            return []
        return [
            c for c in self._last_result.conflicts
            if c.get("severity", 0) >= min_severity
        ]

    def get_conflicts_by_rule_type(self, rule_type: str) -> List[Dict[str, Any]]:
        """按规则类型筛选冲突

        Args:
            rule_type: 规则类型

        Returns:
            指定类型的冲突列表
        """
        if self._last_result is None:
            return []
        return [
            c for c in self._last_result.conflicts
            if c.get("rule_type") == rule_type
        ]
