#!/usr/bin/env python3
"""详细验证Word文档格式的脚本"""

import sys
from pathlib import Path

# 添加当前目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn


def verify_format():
    """详细验证Word文档格式"""
    docx_path = Path(__file__).parent / "data" / "exports" / "test_export.docx"
    
    if not docx_path.exists():
        print(f"错误：文件不存在 - {docx_path}")
        return
    
    print(f"验证文件: {docx_path}")
    print("=" * 60)
    
    doc = Document(str(docx_path))
    
    # 打印所有段落，方便调试
    print("\n所有段落:")
    for i, para in enumerate(doc.paragraphs):
        # 检查是否有边框
        p = para._p
        pBdr = p.find(qn('w:pBdr'))
        has_border = pBdr is not None
        
        print(f"段落 {i+1}: 对齐={para.alignment}, 有边框={has_border}, 文本='{para.text[:50]}...'")
    
    # 详细检查标题
    print("\n" + "=" * 60)
    print("1. 详细检查标题格式:")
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
            print(f"\n   运行 {i+1}:")
            print(f"     文本: {run.text}")
            print(f"     字体: {run.font.name}")
            print(f"     字号: {run.font.size}")
            print(f"     加粗: {run.font.bold}")
            
            if run.font.bold:
                print("     ✓ 字体加粗")
            else:
                print("     ✗ 字体未加粗")
    
    # 详细检查落款
    print("\n" + "=" * 60)
    print("2. 详细检查落款格式:")
    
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
    
    # 详细检查分隔线
    print("\n" + "=" * 60)
    print("3. 详细检查分隔线:")
    print("   查找包含'判决如下'的段落...")
    
    for i, para in enumerate(doc.paragraphs):
        if "判决如下" in para.text:
            print(f"\n   找到'判决如下'在段落 {i+1}:")
            print(f"   文本: {para.text}")
            
            # 检查前几个段落
            print(f"\n   检查前5个段落:")
            for j in range(max(0, i-5), i):
                prev_para = doc.paragraphs[j]
                p = prev_para._p
                pBdr = p.find(qn('w:pBdr'))
                has_border = pBdr is not None
                
                print(f"   段落 {j+1}: 对齐={prev_para.alignment}, 有边框={has_border}, 文本='{prev_para.text[:30]}...'")
                
                if has_border:
                    print(f"   ✓ 段落 {j+1} 有分隔线（边框）")
    
    # 检查文件名格式
    print("\n" + "=" * 60)
    print("4. 检查文件名格式:")
    print(f"   当前测试文件名: {docx_path.name}")
    print("\n   实际导出时的文件名逻辑:")
    print("   - 从case_info中提取案号")
    print("   - 案号格式: 模拟（2026）民初字第001号")
    print("   - 去掉'模拟'前缀: （2026）民初字第001号")
    print("   - 最终文件名: （2026）民初字第001号_判决书.docx")
    
    print("\n" + "=" * 60)
    print("验证完成！")
    print(f"\n请手动打开文件 {docx_path} 检查实际格式：")
    print("1. 标题'民事案件庭审笔录'是否居中加粗")
    print("2. 落款（审判员签名、原告代理人签名、被告代理人签名）是否右对齐")
    print("3. 判决主文（'判决如下'之后）和事实认定（'本院认为'部分）之间是否有分隔线")


if __name__ == "__main__":
    verify_format()
