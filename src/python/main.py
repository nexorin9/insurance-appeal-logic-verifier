"""
医保申诉材料逻辑一致性 CP-SAT 校验器 - Python 命令行入口
支持加载数据、运行检测、输出 JSON/CSV/Console 结果
"""
import argparse
import json
import sys
import logging
from pathlib import Path
from typing import Optional

from data_loader import DataLoaderFacade
from conflict_detector import ConflictDetector
from rules_model import Ruleset

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_data(args: argparse.Namespace) -> tuple:
    """
    加载申诉数据和规则数据

    Args:
        args: 命令行参数

    Returns:
        (appeals_data, ruleset) 元组
    """
    logger.info(f"加载申诉数据: {args.appeals}")
    loader = DataLoaderFacade()

    # 加载申诉数据
    appeals_path = Path(args.appeals)
    appeals_data = loader.load_appeals(str(appeals_path))

    logger.info(f"加载了 {len(appeals_data)} 条申诉记录")

    # 加载规则数据
    logger.info(f"加载规则数据: {args.rules}")
    rules_path = Path(args.rules)
    ruleset = loader.load_rules(str(rules_path))

    logger.info(f"规则加载完成")

    return appeals_data, ruleset


def run_detection(appeals_data, ruleset: Ruleset, args: argparse.Namespace):
    """
    运行冲突检测

    Args:
        appeals_data: 申诉数据
        ruleset: 规则集
        args: 命令行参数

    Returns:
        DetectionResult
    """
    logger.info("开始冲突检测...")

    detector = ConflictDetector(ruleset)

    # 运行检测
    timeout = getattr(args, 'timeout', 30)
    result = detector.detect_conflicts(appeals_data, timeout=timeout)

    logger.info(f"检测完成: 发现 {len(result.conflicts)} 个冲突")

    # 打印详细统计
    if args.verbose:
        summary = detector.get_conflict_summary()
        print("\n=== 冲突统计 ===")
        print(f"总冲突数: {summary['total']}")
        print("\n按规则类型:")
        for rule_type, count in summary.get('by_rule_type', {}).items():
            print(f"  - {rule_type}: {count}")
        print("\n按严重程度:")
        for severity, count in summary.get('by_severity', {}).items():
            print(f"  - 严重程度 {severity}: {count}")

        # 打印求解器统计
        if result.solver_stats:
            print("\n=== 求解器统计 ===")
            stats = result.solver_stats
            print(f"状态: {stats.get('status', 'unknown')}")
            print(f"求解时间: {stats.get('solve_time_ms', 0)} ms")
            print(f"变量数: {stats.get('num_variables', 0)}")
            print(f"约束数: {stats.get('num_constraints', 0)}")

    return result


def save_results(result, args: argparse.Namespace):
    """
    保存检测结果

    Args:
        result: 检测结果
        args: 命令行参数
    """
    output_path = Path(args.output)
    output_path.mkdir(parents=True, exist_ok=True)

    if args.format == 'json':
        output_file = output_path / 'conflicts.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result.to_dict() if hasattr(result, 'to_dict') else {
                'conflicts': [c.__dict__ for c in result.conflicts],
                'summary': result.summary,
                'solver_stats': result.solver_stats
            }, f, ensure_ascii=False, indent=2)
        logger.info(f"结果已保存到: {output_file}")

    elif args.format == 'csv':
        import csv
        output_file = output_path / 'conflicts.csv'
        with open(output_file, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['appeal_id', 'rule_id', 'violated_conditions', 'explanation', 'severity'])
            for c in result.conflicts:
                writer.writerow([
                    c.appeal_id,
                    c.rule_id,
                    ';'.join(c.violated_conditions) if c.violated_conditions else '',
                    c.explanation,
                    c.severity
                ])
        logger.info(f"结果已保存到: {output_file}")

    elif args.format == 'console':
        print("\n" + "=" * 60)
        print("医保申诉材料逻辑一致性检测结果")
        print("=" * 60)

        print(f"\n检测到 {len(result.conflicts)} 个冲突:\n")

        for i, conflict in enumerate(result.conflicts, 1):
            print(f"{i}. 申诉单: {conflict.appeal_id}")
            print(f"   规则ID: {conflict.rule_id}")
            print(f"   违反条件: {', '.join(conflict.violated_conditions) if conflict.violated_conditions else '无'}")
            print(f"   说明: {conflict.explanation}")
            print(f"   严重程度: {conflict.severity}")
            print()

        print("=" * 60)


def main():
    """主入口函数"""
    parser = argparse.ArgumentParser(
        description='医保申诉材料逻辑一致性 CP-SAT 校验器',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py --appeals data/sample_appeals.csv --rules data/sample_rules.json --output /tmp/result --format json
  python main.py --appeals data/sample_appeals.csv --rules data/sample_rules.json --format console --verbose
        """
    )

    parser.add_argument(
        '--appeals',
        required=True,
        help='申诉数据文件路径 (CSV/JSON/Excel)'
    )

    parser.add_argument(
        '--rules',
        required=True,
        help='规则数据文件路径 (JSON)'
    )

    parser.add_argument(
        '--output',
        default='./output',
        help='输出目录路径 (默认: ./output)'
    )

    parser.add_argument(
        '--format',
        choices=['json', 'csv', 'console'],
        default='json',
        help='输出格式 (默认: json)'
    )

    parser.add_argument(
        '--timeout',
        type=int,
        default=30,
        help='CP-SAT 求解器超时时间（秒）(默认: 30)'
    )

    parser.add_argument(
        '--mock-llm',
        action='store_true',
        help='使用 Mock LLM 生成解释'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='打印详细统计信息'
    )

    parser.add_argument(
        '--debug',
        action='store_true',
        help='开启调试模式'
    )

    args = parser.parse_args()

    # 设置日志级别
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("调试模式已开启")

    try:
        # 加载数据
        appeals_data, ruleset = load_data(args)

        # 运行检测
        result = run_detection(appeals_data, ruleset, args)

        # 保存结果
        save_results(result, args)

        logger.info("完成!")
        return 0

    except Exception as e:
        logger.error(f"执行出错: {e}")
        if args.debug:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())