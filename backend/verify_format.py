#!/usr/bin/env python3
"""验证Word文档格式的脚本"""

import sys
from pathlib import Path

# 添加当前目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH


def verify_format():
    """验证Word文档格式"""
    docx_path = Path(__file__).parent / "data" / "exports" / "test_export.docx"
    
    if not docx_path.exists():
        print(f"错误：文件不存在 - {docx_path}")
        return
    
    print(f"验证文件: {docx_path}")
    print("=" * 60)
    
    doc = Document(str(docx_path))
    
    # 检查标题
    print("\n1. 检查标题格式:")
    if len(doc.paragraphs) > 0:
        title_para = doc.paragraphs[0]
        print(f"   标题文本: {title_para.text}")
        print(f"   对齐方式: {title_para.alignment}")
        print(f"   预期对齐: {WD_ALIGN_PARAGRAPH.CENTER}")
        
        if title_para.alignment == WD_ALIGN_PARAGRAPH.CENTER:
            print("   ✓ 标题居中对齐")
        else:
            print("   ✗ 标题未居中对齐")
        
        for i, run in enumerate(title_para.runs):
            print(f"   运行 {i+1}:")
            print(f"     字体: {run.font.name}")
            print(f"     字号: {run.font.size}")
            print(f"     加粗: {run.font.bold}")
            
            if run.font.bold:
                print("     ✓ 字体加粗")
            else:
                print("     ✗ 字体未加粗")
    
    # 检查落款
    print("\n2. 检查落款格式:")
    print("   查找落款部分...")
    
    # 查找包含"审判员签名"的段落
    for i, para in enumerate(doc.paragraphs):
        if "审判员签名" in para.text or "原告代理人签名" in para.text or "被告代理人签名" in para.text:
            print(f"\n   段落 {i+1}:")
            print(f"   文本: {para.text}")
            print(f"   对齐方式: {para.alignment}")
            print(f"   预期对齐: {WD_ALIGN_PARAGRAPH.RIGHT}")
            
            if para.alignment == WD_ALIGN_PARAGRAPH.RIGHT:
                print("   ✓ 右对齐")
            else:
                print("   ✗ 未右对齐")
    
    # 检查分隔线
    print("\n3. 检查分隔线:")
    print("   查找包含'判决如下'的段落...")
    
    # 查找包含"判决如下"的段落
    found_judgment = False
    for i, para in enumerate(doc.paragraphs):
        if "判决如下" in para.text:
            found_judgment = True
            print(f"\n   找到'判决如下'在段落 {i+1}:")
            print(f"   文本: {para.text[:100]}...")
            
            # 检查前一个段落是否有分隔线
            if i > 0:
                prev_para = doc.paragraphs[i-1]
                print(f"\n   前一个段落 {i}:")
                print(f"   文本: '{prev_para.text}'")
                
                # 检查是否有边框（分隔线）
                p = prev_para._p
                # 检查XML中是否有pBdr元素
                from docx.oxml.ns import qn
                pBdr = p.find(qn('w:pBdr'))
                if pBdr is not None:
                    print("   ✓ 找到分隔线（边框）")
                else:
                    print("   ✗ 未找到分隔线（边框）")
    
    if not found_judgment:
        print("   未找到'判决如下'")
    
    # 检查文件名格式
    print("\n4. 检查文件名格式:")
    print(f"   当前文件名: {docx_path.name}")
    print("   预期格式: （2026）模拟法初字第X号_判决书.docx")
    print("   注意：测试文件使用的是固定文件名，实际导出时会使用案号")
    
    # 从case_info中提取案号
    case_info = """# 民间借贷纠纷案（示例）

- 案号：模拟（2026）民初字第001号
- 原告：张某
- 被告：李某
"""
    import re
    match = re.search(r"(?:^|\n)\s*[-*]?\s*案号[:：]\s*(.+)", case_info)
    if match:
        case_num = match.group(1).strip()
        case_num = re.sub(r"^模拟", "", case_num)
        expected_filename = f"{case_num}_判决书.docx"
        print(f"\n   预期文件名（基于案号）: {expected_filename}")
    
    print("\n" + "=" * 60)
    print("验证完成！")
    print(f"\n请手动打开文件 {docx_path} 检查实际格式：")
    print("1. 标题是否居中加粗")
    print("2. 落款（审判员签名等）是否右对齐")
    print("3. 判决主文和事实认定之间是否有分隔线")


if __name__ == "__main__":
    verify_format()
