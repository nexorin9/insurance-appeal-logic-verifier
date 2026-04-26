"""CP-SAT 求解器包装器

封装 OR-Tools CP-SAT 求解器，添加超时控制和结果提取。
"""

from ortools.sat.python import cp_model
from typing import Dict, Any, List, Optional, NamedTuple
from dataclasses import dataclass
import logging
import time

logger = logging.getLogger(__name__)


class Violation(NamedTuple):
    """冲突信息"""
    rule_id: str
    appeal_id: str
    violated_conditions: List[str]
    explanation: str
    severity: int = 3


@dataclass
class SolverStats:
    """求解器统计信息"""
    solve_time_ms: float
    status: str
    num_variables: int
    num_constraints: int
    num_conflicts: int = 0


class CPSatSolver:
    """CP-SAT 求解器包装器

    封装 OR-Tools CP-SAT 求解器，提供超时控制、状态处理和冲突提取功能。
    """

    def __init__(self, model: cp_model.CpModel, timeout_seconds: int = 30):
        """初始化求解器

        Args:
            model: CP-SAT 模型
            timeout_seconds: 超时时间（秒），默认 30 秒
        """
        self.model = model
        self.timeout_seconds = timeout_seconds
        self._last_result: Optional[cp_model.CpSolverService] = None
        self._last_status: Optional[int] = None
        self._last_assignment: Optional[cp_model.CpSolver] = None

    def solve(self) -> Dict[str, Any]:
        """执行求解

        Returns:
            包含 status, assignment, objective 的字典
        """
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = self.timeout_seconds
        solver.parameters.log_search_progress = False

        # 执行求解
        logger.info(f"开始求解，超时时间: {self.timeout_seconds}s")
        start_time = __import__('time').time()

        try:
            status = solver.solve(self.model)
            solve_time = (time.time() - start_time) * 1000  # 转换为毫秒
        except Exception as e:
            logger.error(f"求解过程出错: {e}")
            return {
                "status": "ERROR",
                "assignment": None,
                "objective": None,
                "solve_time_ms": 0,
                "error": str(e)
            }

        self._last_status = status
        self._last_assignment = solver

        # 映射求解状态
        status_map = {
            cp_model.OPTIMAL: "OPTIMAL",
            cp_model.FEASIBLE: "FEASIBLE",
            cp_model.INFEASIBLE: "INFEASIBLE",
            cp_model.UNKNOWN: "UNKNOWN",
            cp_model.MODEL_INVALID: "MODEL_INVALID",
        }
        status_name = status_map.get(status, f"UNKNOWN({status})")

        logger.info(f"求解完成，状态: {status_name}，耗时: {solve_time:.2f}ms")

        return {
            "status": status_name,
            "assignment": solver if status in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None,
            "objective": solver.objective_value if hasattr(solver, 'objective_value') and status in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None,
            "solve_time_ms": solve_time,
            "num_variables": len(self.model.proto.variables),
            "num_constraints": len(self.model.proto.constraints)
        }

    def extract_violations(
        self,
        assignment: cp_model.CpSolver,
        ruleset: Any
    ) -> List[Violation]:
        """从求解结果中提取冲突

        注意：CP-SAT 求解器找到的是满足约束的解，
        冲突需要通过额外的分析来检测不满足约束的情况。

        Args:
            assignment: 求解器赋值对象
            ruleset: 规则集

        Returns:
            冲突列表
        """
        if assignment is None:
            return []

        violations: List[Violation] = []
        boolean_vars = getattr(self, '_boolean_vars', {})

        # 对于 INFEASIBLE 模型，尝试找到冲突集合
        if self._last_status == cp_model.INFEASIBLE:
            # 使用 CP-SAT 的冲突检测功能
            conflicts = self.model.find_all_conflicts()
            for rule in ruleset.get_all_rules():
                if rule.rule_id in conflicts:
                    violations.append(Violation(
                        rule_id=rule.rule_id,
                        appeal_id="",
                        violated_conditions=rule.conditions,
                        explanation=f"规则 {rule.rule_id} 违反: {rule.description}",
                        severity=rule.severity
                    ))
            return violations

        # 对于 FEASIBLE/OPTIMAL，找到违反约束的情况
        for (appeal_id, condition_name), var in boolean_vars.items():
            try:
                value = assignment.value(var)
                if value == 1:  # 变量为真时检查约束
                    pass  # 实际冲突检测逻辑在 conflict_detector.py 中
            except Exception:
                continue

        return violations

    def get_status_name(self, status: int) -> str:
        """获取状态名称"""
        status_map = {
            cp_model.OPTIMAL: "OPTIMAL",
            cp_model.FEASIBLE: "FEASIBLE",
            cp_model.INFEASIBLE: "INFEASIBLE",
            cp_model.UNKNOWN: "UNKNOWN",
            cp_model.MODEL_INVALID: "MODEL_INVALID",
        }
        return status_map.get(status, f"UNKNOWN({status})")

    def is_feasible(self) -> bool:
        """判断最后求解结果是否可行"""
        if self._last_status is None:
            return False
        return self._last_status in (cp_model.OPTIMAL, cp_model.FEASIBLE)

    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        return {
            "num_variables": len(self.model.proto.variables),
            "num_constraints": len(self.model.proto.constraints)
        }
