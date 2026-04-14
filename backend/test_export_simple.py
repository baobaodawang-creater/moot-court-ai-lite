#!/usr/bin/env python3
"""简单测试导出功能的脚本"""

import sys
from pathlib import Path

# 添加当前目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

from core.docx_exporter import TrialDocxExporter


def test_export():
    """测试导出功能"""
    print("开始测试导出功能...")
    
    # 模拟案件信息
    case_info = """# 民间借贷纠纷案（示例）

- 案号：模拟（2026）民初字第001号
- 原告：张某
- 被告：李某
- 争议焦点：
  1. 借款是否实际交付；
  2. 被告是否已部分还款；
  3. 借款本金 30 万元剩余部分及利息如何计算。
"""
    
    # 模拟庭审记录
    utterances = [
        {
            "stage": "INIT",
            "role": "judge",
            "content": "现在开庭。案号为（2026）沪0115民初31888号，案由民间借贷纠纷。先核实到庭人员身份：原告陈某及其委托诉讼代理人，被告李某及其委托诉讼代理人均到庭。"
        },
        {
            "stage": "PLAINTIFF_STATEMENT",
            "role": "plaintiff",
            "content": "原告陈述：2024年3月6日，被告因资金周转向原告借款30万元，约定月利率2%，借期6个月。原告当日通过银行转账将30万元汇入被告账户。借款到期后，被告仅偿还了部分款项，尚欠本金20万元及相应利息未还。"
        },
        {
            "stage": "DEFENDANT_DEFENSE",
            "role": "defendant",
            "content": "被告答辩：认可收到原告30万元转账，但该款项并非借款，而是双方合作项目的投资款。被告已向原告偿还了10万元，其中6万元是银行转账，4万元是现金支付。"
        },
        {
            "stage": "JUDGMENT",
            "role": "judge",
            "content": "本院认为：其一，关于借贷关系成立。原告提交的借条原件与2024年3月6日30万元转账记录能够相互印证，被告亦认可收款事实，依据《民法典》第六百七十九条，应认定借款合同成立并已实际履行交付义务。其二，关于还款事实。被告主张已还本金10万元，其中转账6万元有银行流水佐证，本院予以确认；其余现金4万元仅有单方陈述及关联证言，证明力不足，不予采信。其三，关于利息标准。借条约定月利率2%，明显高于合同成立时一年期LPR四倍。依照《最高人民法院关于审理民间借贷案件适用法律若干问题的规定》第二十五条，对超过部分本院不予支持，利息按LPR四倍上限核定。判决如下：一、被告于本判决生效之日起十日内向原告偿还借款本金20万元；二、被告按上述司法保护标准向原告支付相应利息；三、驳回原告超出部分利息请求。"
        }
    ]
    
    print(f"案件信息: {case_info[:100]}...")
    print(f"庭审记录数量: {len(utterances)}")
    
    # 测试导出
    exporter = TrialDocxExporter()
    output_path = Path(__file__).parent / "data" / "exports" / "test_export.docx"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    trial_id = "test-trial-001"
    case_name = "民间借贷纠纷案"
    
    print(f"导出到: {output_path}")
    
    exporter.export(
        output_path=str(output_path),
        trial_id=trial_id,
        case_name=case_name,
        case_info=case_info,
        utterances=utterances,
    )
    
    print(f"导出成功! 文件已保存到: {output_path}")
    print(f"请打开该文件检查格式是否正确。")
    
    # 检查文件是否存在
    if output_path.exists():
        print(f"文件大小: {output_path.stat().st_size} 字节")
    else:
        print("错误：文件不存在")


if __name__ == "__main__":
    test_export()
