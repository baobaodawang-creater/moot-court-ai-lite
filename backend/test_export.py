#!/usr/bin/env python3
"""测试导出功能的脚本"""

import sys
from pathlib import Path

# 添加当前目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

from core.docx_exporter import TrialDocxExporter
from core.context_builder import ContextBuilder
from core.replay_loader import ReplayLoader


def test_export():
    """测试导出功能"""
    print("开始测试导出功能...")
    
    # 加载示例案件
    case_name = "sample_case"
    context_builder = ContextBuilder(cases_dir=Path(__file__).parent / "cases")
    case_data = context_builder.load_case(case_name)
    
    print(f"案件名称: {case_name}")
    print(f"案件信息: {case_data.case_info}")
    
    # 加载示例庭审记录
    replay_loader = ReplayLoader(replays_dir=Path(__file__).parent / "data" / "replays")
    replay_files = list(replay_loader.replays_dir.glob("*.json"))
    
    if not replay_files:
        print("没有找到示例庭审记录")
        return
    
    # 使用第一个示例庭审记录
    replay_file = replay_files[0]
    print(f"使用示例庭审记录: {replay_file.name}")
    
    replay = replay_loader.load(replay_file.stem)
    utterances = replay.utterances
    
    print(f"庭审记录数量: {len(utterances)}")
    
    # 测试导出
    exporter = TrialDocxExporter()
    output_path = Path(__file__).parent / "data" / "exports" / "test_export.docx"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    trial_id = "test-trial-001"
    
    print(f"导出到: {output_path}")
    
    exporter.export(
        output_path=str(output_path),
        trial_id=trial_id,
        case_name=case_name,
        case_info=case_data.case_info,
        utterances=utterances,
    )
    
    print(f"导出成功! 文件已保存到: {output_path}")
    print(f"请打开该文件检查格式是否正确。")


if __name__ == "__main__":
    test_export()
