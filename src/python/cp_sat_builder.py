"""CP-SAT 约束模型构建器

将医保申诉规则转换为 OR-Tools CP-SAT 约束模型。
"""

from ortools.sat.python import cp_model
from typing import Dict, Any, List, Tuple, Optional
from rules_model import (
    Ruleset, Rule, MutualExclusionRule, ImplicationRule,
    CardinalityRule, TimeWindowRule
)


class CPSatModelBuilder:
    """CP-SAT 约束模型构建器

    将医保规则转换为 CP-SAT 约束，并创建相应的布尔变量。
    """

    def __init__(self):
        self.model = cp_model.CpModel()
        self._variables: Dict[Tuple[str, str], Any] = {}  # (appeal_id, condition_name) -> var
        self._appeal_conditions: Dict[str, List[str]] = {}  # appeal_id -> conditions

    def create_boolean_var(self, appeal_id: str, condition_name: str) -> Any:
        """为申诉记录创建布尔变量

        Args:
            appeal_id: 申诉记录ID
            condition_name: 条件名称

        Returns:
            CP-SAT 布尔变量
        """
        key = (appeal_id, condition_name)
        if key not in self._variables:
            var_name = f"appeal_{appeal_id}_{condition_name}"
            self._variables[key] = self.model.new_bool_var(var_name)
        return self._variables[key]

    def create_integer_var(
        self, appeal_id: str, var_name: str, min_val: int, max_val: int
    ) -> Any:
        """为申诉记录创建整数变量

        Args:
            appeal_id: 申诉记录ID
            var_name: 变量名
            min_val: 最小值
            max_val: 最大值

        Returns:
            CP-SAT 整数变量
        """
        name = f"appeal_{appeal_id}_{var_name}"
        return self.model.new_int_var(min_val, max_val, name)

    def add_mutual_exclusion(self, rule: MutualExclusionRule) -> None:
        """添加互斥约束：两个条件不能同时为真

        实现：AddBoolAnd([not A, not B]) 即 !(A and B)
        等价于 A + B <= 1

        Args:
            rule: 互斥规则
        """
        if len(rule.conditions) != 2:
            return

        cond_a, cond_b = rule.conditions[0], rule.conditions[1]

        for appeal_id, conditions in self._appeal_conditions.items():
            if cond_a in conditions and cond_b in conditions:
                var_a = self.create_boolean_var(appeal_id, cond_a)
                var_b = self.create_boolean_var(appeal_id, cond_b)
                # 互斥：A 和 B 不能同时为真
                # 即 AddBoolAnd([not A, not B])
                self.model.add_bool_and([var_a.not_variable(), var_b.not_variable()])

    def add_implication(self, rule: ImplicationRule) -> None:
        """添加蕴含约束：条件A为真则条件B必须为真

        实现：AddImplies(A, B) 即 A -> B

        Args:
            rule: 蕴含规则
        """
        if len(rule.conditions) < 2:
            return

        cond_a = rule.conditions[0]
        # B 可以是多个条件，全部必须为真
        cond_bs = rule.conditions[1:]

        for appeal_id, conditions in self._appeal_conditions.items():
            if cond_a in conditions:
                var_a = self.create_boolean_var(appeal_id, cond_a)
                var_bs = [self.create_boolean_var(appeal_id, cond_b) for cond_b in cond_bs]
                # 蕴含：A -> B (如果 A 为真，则所有 B 必须为真)
                for var_b in var_bs:
                    self.model.add_implication(var_a, var_b)

    def add_cardinality_limit(self, rule: CardinalityRule) -> None:
        """添加数量限制约束：某类操作不超过N次

        实现：根据 time_unit 限制条件在时间窗口内的出现次数

        Args:
            rule: 数量限制规则
        """
        if not rule.conditions:
            return

        target_condition = rule.conditions[0]
        max_count = rule.max_count

        # 统计所有申诉中该条件的出现次数
        # 使用整数变量记录每个申诉中该条件的值（0或1）
        condition_vars = []
        for appeal_id, conditions in self._appeal_conditions.items():
            if target_condition in conditions:
                var = self.create_boolean_var(appeal_id, target_condition)
                condition_vars.append(var)

        if condition_vars:
            # 添加基数约束：sum <= max_count
            self.model.add_sum_less_or_equal(condition_vars, max_count)

    def add_time_window(self, rule: TimeWindowRule) -> None:
        """添加时间窗口约束：某操作在时间窗口内必须完成

        Args:
            rule: 时间窗口规则
        """
        if not rule.conditions or not rule.required_condition:
            return

        window_conditions = rule.conditions
        required = rule.required_condition

        for appeal_id, conditions in self._appeal_conditions.items():
            # 检查时间窗口条件是否满足
            window_vars = []
            for wc in window_conditions:
                if wc in conditions:
                    window_vars.append(self.create_boolean_var(appeal_id, wc))

            if window_vars and required in conditions:
                required_var = self.create_boolean_var(appeal_id, required)
                # 如果时间窗口条件存在，则必须条件也必须存在
                for window_var in window_vars:
                    self.model.add_implication(window_var, required_var)

    def build(self, appeals: List[Dict[str, Any]], ruleset: Ruleset) -> Tuple[cp_model.CpModel, Dict[str, Any]]:
        """构建完整的 CP-SAT 模型

        Args:
            appeals: 申诉记录列表
            ruleset: 规则集

        Returns:
            (CP Model, 变量映射)
        """
        self.model = cp_model.CpModel()
        self._variables = {}
        self._appeal_conditions = {}

        # 步骤1：为每个申诉提取条件并创建变量
        for appeal in appeals:
            appeal_id = str(appeal.get("appeal_id", ""))
            if not appeal_id:
                continue

            # 从申诉记录中提取所有条件
            conditions = []

            # 诊断
            diagnosis = appeal.get("diagnosis", "")
            if diagnosis:
                conditions.append(f"diagnosis_{diagnosis}")

            # 操作/手术
            procedures = appeal.get("procedures", [])
            if isinstance(procedures, str):
                procedures = [p.strip() for p in procedures.split(",")]
            for proc in procedures:
                if proc:
                    conditions.append(f"procedure_{proc}")

            # 药品
            drugs = appeal.get("drugs", [])
            if isinstance(drugs, str):
                drugs = [d.strip() for d in drugs.split(",")]
            for drug in drugs:
                if drug:
                    conditions.append(f"drug_{drug}")

            self._appeal_conditions[appeal_id] = conditions

            # 为每个条件创建布尔变量
            for cond in conditions:
                self.create_boolean_var(appeal_id, cond)

        # 步骤2：根据规则类型添加约束
        for rule in ruleset.get_all_rules():
            if isinstance(rule, MutualExclusionRule):
                self.add_mutual_exclusion(rule)
            elif isinstance(rule, ImplicationRule):
                self.add_implication(rule)
            elif isinstance(rule, CardinalityRule):
                self.add_cardinality_limit(rule)
            elif isinstance(rule, TimeWindowRule):
                self.add_time_window(rule)

        # 步骤3：创建变量映射供后续使用
        variable_mapping = {
            "model": self.model,
            "boolean_vars": self._variables,
            "appeal_conditions": self._appeal_conditions
        }

        return self.model, variable_mapping

    def get_variable(self, appeal_id: str, condition_name: str) -> Optional[Any]:
        """获取已创建的变量"""
        key = (appeal_id, condition_name)
        return self._variables.get(key)

    def get_model_stats(self) -> Dict[str, Any]:
        """获取模型统计信息"""
        return {
            "num_variables": len(self._variables),
            "num_appeals": len(self._appeal_conditions),
            "total_conditions": sum(len(c) for c in self._appeal_conditions.values())
        }
