"""
申诉材料解析器 - 解析申诉材料文本，提取关键字段
"""
import re
from typing import NamedTuple, Optional
from datetime import datetime


class AppealRecord(NamedTuple):
    """申诉记录数据结构"""
    appeal_id: str
    patient_id: str
    diagnosis: str
    procedures: list[str]
    drugs: list[str]
    dates: tuple[Optional[str], Optional[str]]
    total_amount: float


class AppealParser:
    """申诉材料解析器"""

    # 常见诊断关键词
    DIAGNOSIS_KEYWORDS = [
        '诊断', '确诊', '入院诊断', '出院诊断', '门诊诊断', '临床诊断',
        '检查诊断', '病理诊断', '影像诊断', '术前诊断', '术后诊断'
    ]

    # 常见操作关键词
    PROCEDURE_KEYWORDS = [
        '手术', '操作', '治疗', '处置', '检查', '检验', '穿刺', '活检',
        '介入', '放射治疗', '化疗', '放疗', '透析', '输血', '麻醉',
        '胃镜', '肠镜', '支气管镜', '腹腔镜', '胸腔镜', '关节镜'
    ]

    # 常见药品关键词（西药、中成药、中药）
    DRUG_KEYWORDS = [
        '药物', '药品', '用药', '服药', '注射', '静滴', '静注', '口服',
        '头孢', '青霉素', '阿莫西林', '阿奇霉素', '左氧氟沙星', '莫西沙星',
        '阿司匹林', '布洛芬', '对乙酰氨基酚', '华法林', '利伐沙班',
        '二甲双胍', '胰岛素', '阿卡波糖', '格列美脲',
        '奥美拉唑', '兰索拉唑', '泮托拉唑', '雷贝拉唑',
        '氯吡格雷', '替格瑞洛', '阿托伐他汀', '瑞舒伐他汀',
        '中药', '中成药', '煎药', '汤剂', '颗粒', '丸剂', '胶囊', '片剂'
    ]

    # 日期模式
    DATE_PATTERNS = [
        r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
        r'(\d{4}\d{6})',
        r'(\d{4}年\d{1,2}月\d{1,2}日)',
    ]

    def __init__(self):
        """初始化解析器"""
        self._compiled_date_patterns = [
            re.compile(p) for p in self.DATE_PATTERNS
        ]

    def normalize_field(self, text: str) -> str:
        """去除多余空白、统一编码"""
        if not text:
            return ""
        # 替换多种空白字符为单个空格
        text = re.sub(r'\s+', ' ', text)
        # 去除首尾空白
        text = text.strip()
        return text

    def extract_date_range(self, text: str) -> tuple[Optional[str], Optional[str]]:
        """从文本中提取日期范围"""
        dates = []
        for pattern in self._compiled_date_patterns:
            matches = pattern.findall(text)
            dates.extend(matches)

        if not dates:
            return None, None

        # 解析日期
        parsed_dates = []
        for date_str in dates:
            try:
                # 尝试多种格式
                for fmt in ['%Y-%m-%d', '%Y/%m/%d', '%Y%m%d', '%Y年%m月%d日']:
                    try:
                        dt = datetime.strptime(date_str.replace('年', '-').replace('月', '-').replace('日', ''), fmt.replace('年', '-').replace('月', '-').replace('日', ''))
                        parsed_dates.append(dt)
                        break
                    except ValueError:
                        continue
            except Exception:
                continue

        if len(parsed_dates) == 0:
            return None, None
        elif len(parsed_dates) == 1:
            return parsed_dates[0].strftime('%Y-%m-%d'), None
        else:
            # 返回最早和最晚的日期
            parsed_dates.sort()
            return parsed_dates[0].strftime('%Y-%m-%d'), parsed_dates[-1].strftime('%Y-%m-%d')

    def extract_procedures(self, text: str) -> list[str]:
        """从文本中提取操作/手术名称"""
        procedures = []

        # 按行分割文本
        lines = text.split('\n')

        for line in lines:
            line = self.normalize_field(line)
            # 检查是否包含操作关键词且在冒号或破折号后有内容
            for keyword in self.PROCEDURE_KEYWORDS:
                if keyword in line:
                    # 提取冒号或破折号后的内容
                    parts = re.split(r'[:：\-–—]', line)
                    if len(parts) > 1:
                        procedure = self.normalize_field(parts[-1])
                        if procedure and len(procedure) > 1:
                            procedures.append(procedure)
                    break

        # 去重
        return list(dict.fromkeys(procedures))

    def extract_drugs(self, text: str) -> list[str]:
        """从文本中提取药品名称"""
        drugs = []

        lines = text.split('\n')

        for line in lines:
            line = self.normalize_field(line)
            for keyword in self.DRUG_KEYWORDS:
                if keyword in line:
                    parts = re.split(r'[:：\-–—]', line)
                    if len(parts) > 1:
                        drug = self.normalize_field(parts[-1])
                        if drug and len(drug) > 1:
                            drugs.append(drug)
                    break

        return list(dict.fromkeys(drugs))

    def parse_appeal_text(self, raw_text: str) -> AppealRecord:
        """解析申诉材料文本，提取关键字段"""
        if not raw_text:
            raise ValueError("原始文本不能为空")

        text = self.normalize_field(raw_text)
        lines = text.split('\n')

        appeal_id = ""
        patient_id = ""
        diagnosis = ""
        procedures = []
        drugs = []
        dates = (None, None)
        total_amount = 0.0

        # 提取申诉编号
        id_patterns = [
            r'申诉编号[：:\s]*([A-Z0-9\-]+)',
            r'编号[：:\s]*([A-Z0-9\-]+)',
            r' APPEAL[_\s]*([A-Z0-9\-]+)',
        ]
        for pattern in id_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                appeal_id = match.group(1)
                break

        # 提取患者ID
        patient_patterns = [
            r'患者ID[：:\s]*([A-Z0-9\-]+)',
            r'患者编号[：:\s]*([A-Z0-9\-]+)',
            r'PATIENT[_\s]*([A-Z0-9\-]+)',
        ]
        for pattern in patient_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                patient_id = match.group(1)
                break

        # 提取诊断
        for line in lines:
            line_clean = self.normalize_field(line)
            for keyword in self.DIAGNOSIS_KEYWORDS:
                if keyword in line_clean:
                    parts = re.split(r'[:：\-–—]', line_clean)
                    if len(parts) > 1:
                        diag = self.normalize_field(parts[-1])
                        if diag and len(diag) > 2:
                            diagnosis = diag
                            break
            if diagnosis:
                break

        # 提取日期范围
        dates = self.extract_date_range(text)

        # 提取操作
        procedures = self.extract_procedures(text)

        # 提取药品
        drugs = self.extract_drugs(text)

        # 提取总金额
        amount_patterns = [
            r'总金额[：:\s]*([¥$]?\d+(?:\.\d{1,2})?)',
            r'费用总额[：:\s]*([¥$]?\d+(?:\.\d{1,2})?)',
            r'合计[：:\s]*([¥$]?\d+(?:\.\d{1,2})?)',
            r'Total[_\s]*[：:\s]*([¥$]?\d+(?:\.\d{1,2})?)',
        ]
        for pattern in amount_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amount_str = match.group(1).replace('¥', '').replace('$', '')
                try:
                    total_amount = float(amount_str)
                except ValueError:
                    total_amount = 0.0
                break

        return AppealRecord(
            appeal_id=appeal_id,
            patient_id=patient_id,
            diagnosis=diagnosis,
            procedures=procedures,
            drugs=drugs,
            dates=dates,
            total_amount=total_amount
        )


if __name__ == '__main__':
    # 简单测试
    sample_text = """
    申诉编号：AP2024001234
    患者ID：P2024005678
    入院诊断：急性阑尾炎
    手术：阑尾切除术
    用药：头孢呋辛 1.5g 静滴 bid
    住院日期：2024-03-01 至 2024-03-05
    总金额：¥12345.67
    """

    parser = AppealParser()
    record = parser.parse_appeal_text(sample_text)
    print(f"申诉ID: {record.appeal_id}")
    print(f"患者ID: {record.patient_id}")
    print(f"诊断: {record.diagnosis}")
    print(f"操作: {record.procedures}")
    print(f"药品: {record.drugs}")
    print(f"日期: {record.dates}")
    print(f"总金额: {record.total_amount}")