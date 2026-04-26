"""
Mock LLM 解释生成器 - 生成冲突解释文本（后续可替换为真实 API）
"""
import os
from typing import Protocol, runtime_checkable


class Violation:
    """冲突数据类（与 solver.py 中的 Violation 命名元组兼容）"""
    def __init__(self, rule_id: str, appeal_id: str, violated_conditions: list, explanation: str, severity: int = 3):
        self.rule_id = rule_id
        self.appeal_id = appeal_id
        self.violated_conditions = violated_conditions
        self.explanation = explanation
        self.severity = severity


class Ruleset:
    """规则集（与 rules_model.py 中的 Ruleset 类兼容）"""
    def __init__(self):
        self.rules = {}

    def add_rule(self, rule):
        self.rules[rule.rule_id] = rule

    def get_rule(self, rule_id: str):
        return self.rules.get(rule_id)


@runtime_checkable
class LLMInterface(Protocol):
    """LLM 接口抽象基类"""
    def generate_conflict_explanation(self, violation: Violation, ruleset: Ruleset) -> str:
        """生成冲突解释"""
        ...

    def generate_fix_suggestion(self, violation: Violation) -> str:
        """生成修复建议"""
        ...

    def generate_appeal_narrative(self, conflicts: list) -> str:
        """生成申诉叙述"""
        ...


class MockLLMGenerator:
    """Mock LLM 生成器（用于测试和演示）"""

    SEVERITY_LABELS = {
        1: "提示",
        2: "警告",
        3: "注意",
        4: "严重",
        5: "危急"
    }

    RULE_TYPE_LABELS = {
        "mutual_exclusion": "互斥规则",
        "implication": "蕴含规则",
        "cardinality": "数量限制",
        "time_window": "时间窗口"
    }

    def __init__(self, use_mock: bool = True):
        """
        初始化 Mock LLM 生成器

        Args:
            use_mock: 是否使用 mock 模式（True 时生成固定回复，False 时尝试调用真实 API）
        """
        self.use_mock = use_mock or os.environ.get("USE_MOCK_LLM", "true").lower() == "true"

    def _get_rule_info(self, rule_id: str, ruleset: Ruleset) -> dict:
        """获取规则信息"""
        rule = ruleset.get_rule(rule_id) if ruleset else None
        if rule:
            return {
                "rule_id": rule.rule_id,
                "rule_type": getattr(rule, 'rule_type', 'unknown'),
                "description": getattr(rule, 'description', ''),
                "severity": getattr(rule, 'severity', 3)
            }
        return {"rule_id": rule_id, "rule_type": "unknown", "description": "", "severity": 3}

    def generate_conflict_explanation(self, violation: Violation, ruleset: Ruleset) -> str:
        """
        生成冲突解释文本

        Args:
            violation: 冲突对象
            ruleset: 规则集

        Returns:
            冲突解释文本
        """
        if self.use_mock:
            return self._generate_mock_explanation(violation, ruleset)
        else:
            # TODO: 调用真实 LLM API
            return self._generate_mock_explanation(violation, ruleset)

    def _generate_mock_explanation(self, violation: Violation, ruleset: Ruleset) -> str:
        """生成 Mock 解释"""
        rule_info = self._get_rule_info(violation.rule_id, ruleset)
        rule_type = self.RULE_TYPE_LABELS.get(rule_info['rule_type'], rule_info['rule_type'])
        severity_label = self.SEVERITY_LABELS.get(violation.severity, "未知")

        explanation = f"""【{severity_label}】申诉单 {violation.appeal_id} 违反 {rule_type}：

• 规则ID：{violation.rule_id}
• 规则说明：{rule_info['description']}
• 违反条件：{', '.join(violation.violated_conditions) if violation.violated_conditions else '未指明'}

冲突详情：
{violation.explanation}

请根据上述信息准备申诉材料，重点说明 {', '.join(violation.violated_conditions)} 相关情况。"""

        return explanation

    def generate_fix_suggestion(self, violation: Violation) -> str:
        """
        生成修复建议文本

        Args:
            violation: 冲突对象

        Returns:
            修复建议文本
        """
        rule_type = getattr(violation, 'rule_type', 'unknown')
        rule_type_label = self.RULE_TYPE_LABELS.get(rule_type, rule_type)

        suggestions = []

        # 根据规则类型生成建议
        if rule_type == "mutual_exclusion":
            suggestions.append("• 检查是否存在两项互斥的操作/药品同时使用的情况")
            suggestions.append("• 如确需同时使用，请准备充分的医学理由说明")
            suggestions.append("• 补充相关专家会诊意见或临床指南依据")
        elif rule_type == "implication":
            suggestions.append("• 检查规则要求的关联操作/检查是否完整执行")
            suggestions.append("• 如有客观原因导致关联项目未执行，请提供情况说明")
            suggestions.append("• 补充必要的审批或豁免文件")
        elif rule_type == "cardinality":
            suggestions.append("• 检查相关操作/药品的使用次数是否超出规定限制")
            suggestions.append("• 如为合理治疗需要，请准备分段说明（不同时间段）")
            suggestions.append("• 提供科室/主治医师的说明材料")
        elif rule_type == "time_window":
            suggestions.append("• 检查操作时间节点是否符合规则要求")
            suggestions.append("• 如有特殊原因导致时间窗口不符，请说明原因")
            suggestions.append("• 提供时间相关的记录或证明材料")
        else:
            suggestions.append("• 请仔细核对申诉材料与医保规则的一致性")
            suggestions.append("• 补充必要的支持性材料")

        return f"""【整改建议】申诉单 {violation.appeal_id} 的 {rule_type_label} 冲突修复建议：

{chr(10).join(suggestions)}

注意事项：
1. 建议在提交申诉前完成上述整改
2. 整改后的材料需与原始申诉单一并提交
3. 如有特殊情况无法完全按照建议整改，请在申诉书中详细说明原因"""

    def generate_appeal_narrative(self, conflicts: list) -> str:
        """
        生成申诉叙述文本

        Args:
            conflicts: 冲突列表

        Returns:
            申诉叙述文本
        """
        if not conflicts:
            return "未检测到冲突，建议按正常流程提交材料。"

        conflict_count = len(conflicts)
        appeal_ids = list(set(getattr(c, 'appeal_id', '未知') for c in conflicts))

        narrative = f"""医保申诉材料说明

一、总体情况

本批次共涉及 {conflict_count} 项潜在冲突，涉及申诉单 {len(appeal_ids)} 份：
{', '.join(appeal_ids)}

二、冲突分类说明

"""

        # 按规则类型分组
        by_type = {}
        for c in conflicts:
            rule_type = getattr(c, 'rule_type', 'unknown')
            if rule_type not in by_type:
                by_type[rule_type] = []
            by_type[rule_type].append(c)

        for rule_type, type_conflicts in by_type.items():
            rule_type_label = self.RULE_TYPE_LABELS.get(rule_type, rule_type)
            narrative += f"1. {rule_type_label}相关（共 {len(type_conflicts)} 项）\n"

            for c in type_conflicts:
                narrative += f"   • {c.appeal_id}：{getattr(c, 'explanation', '无详细说明')}\n"

            narrative += "\n"

        narrative += """三、医学必要性说明

上述各项操作/药品使用均具有充分的医学必要性，具体说明如下：

（此处由申请人根据实际情况填写）

四、附件材料清单

1. 科室说明
2. 主治医师意见
3. 相关检查报告
4. 专家会诊意见（如有）
5. 其他支持性材料

申请人签名：________________
日期：________________
"""

        return narrative


class RealLLMGenerator:
    """真实 LLM API 生成器（预留接口）"""

    def __init__(self, api_key: str = None, base_url: str = None, model: str = "gpt-4"):
        """
        初始化真实 LLM 生成器

        Args:
            api_key: API 密钥
            base_url: API 基础 URL
            model: 模型名称
        """
        self.api_key = api_key or os.environ.get("LLM_API_KEY", "")
        self.base_url = base_url or os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
        self.model = model

    def generate_conflict_explanation(self, violation: Violation, ruleset: Ruleset) -> str:
        """使用真实 LLM 生成冲突解释"""
        # TODO: 实现真实的 LLM API 调用
        mock = MockLLMGenerator(use_mock=True)
        return mock.generate_conflict_explanation(violation, ruleset)

    def generate_fix_suggestion(self, violation: Violation) -> str:
        """使用真实 LLM 生成修复建议"""
        mock = MockLLMGenerator(use_mock=True)
        return mock.generate_fix_suggestion(violation)

    def generate_appeal_narrative(self, conflicts: list) -> str:
        """使用真实 LLM 生成申诉叙述"""
        mock = MockLLMGenerator(use_mock=True)
        return mock.generate_appeal_narrative(conflicts)


if __name__ == '__main__':
    # 简单测试
    violation = Violation(
        rule_id="R001",
        appeal_id="AP2024001234",
        violated_conditions=["手术与药品互斥"],
        explanation="该申诉单同时包含阑尾切除术和保守药物治疗，存在逻辑矛盾",
        severity=3
    )

    ruleset = Ruleset()

    mock = MockLLMGenerator()
    print(mock.generate_conflict_explanation(violation, ruleset))
    print("\n" + "=" * 50 + "\n")
    print(mock.generate_fix_suggestion(violation))
    print("\n" + "=" * 50 + "\n")
    print(mock.generate_appeal_narrative([violation]))