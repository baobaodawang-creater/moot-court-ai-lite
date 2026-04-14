#!/usr/bin/env python3
"""测试边框添加功能的脚本（修正版）"""

import sys
from pathlib import Path

# 添加当前目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def test_add_horizontal_line():
    """测试添加水平线"""
    doc = Document()
    
    # 添加标题
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title.add_run("测试标题")
    title_run.font.name = "宋体"
    title_run.font.size = Pt(20)
    title_run.font.bold = True
    title_run._element.rPr.rFonts.set(qn('w:eastAsia'), "宋体")
    
    # 添加一个空段落
    doc.add_paragraph()
    
    # 添加一个带边框的段落（测试1：使用当前方法）
    p1 = doc.add_paragraph("测试段落1（当前方法）")
    
    # 调试：打印p1的XML
    print("=" * 60)
    print("测试1：当前方法")
    print("=" * 60)
    
    # 使用当前方法添加边框
    p = p1._p
    pPr = p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '12')  # 增加边框大小
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '000000')  # 黑色
    pBdr.append(bottom)
    pPr.append(pBdr)
    
    print(f"添加边框后的XML:\n{p1._p.xml}")
    
    # 检查是否有pBdr元素（修正版：使用XPath查找所有后代元素）
    print("\n检查边框（修正版）:")
    
    # 方法1：先找到pPr，然后找到pBdr
    pPr_elem = p1._p.find(qn('w:pPr'))
    if pPr_elem is not None:
        pBdr_elem = pPr_elem.find(qn('w:pBdr'))
        print(f"方法1 - 是否找到pBdr元素: {pBdr_elem is not None}")
        if pBdr_elem is not None:
            print(f"pBdr元素的XML:\n{pBdr_elem.xml}")
    
    # 方法2：使用XPath查找所有后代元素中的pBdr
    pBdr_elem2 = p1._p.find('.//' + qn('w:pBdr'))
    print(f"方法2 - 是否找到pBdr元素: {pBdr_elem2 is not None}")
    if pBdr_elem2 is not None:
        print(f"pBdr元素的XML:\n{pBdr_elem2.xml}")
    
    # 添加一个空段落
    doc.add_paragraph()
    
    # 测试2：测试空段落的边框
    print("\n" + "=" * 60)
    print("测试2：空段落的边框")
    print("=" * 60)
    
    p2 = doc.add_paragraph()  # 空段落
    
    # 添加边框
    p = p2._p
    pPr = p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '12')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '000000')
    pBdr.append(bottom)
    pPr.append(pBdr)
    
    print(f"添加边框后的XML:\n{p2._p.xml}")
    
    # 检查边框
    pBdr_elem = p2._p.find('.//' + qn('w:pBdr'))
    print(f"\n是否找到pBdr元素: {pBdr_elem is not None}")
    if pBdr_elem is not None:
        print(f"pBdr元素的XML:\n{pBdr_elem.xml}")
    
    # 添加一个空段落
    doc.add_paragraph()
    
    # 测试3：测试完整的_add_horizontal_line方法
    print("\n" + "=" * 60)
    print("测试3：完整的_add_horizontal_line方法")
    print("=" * 60)
    
    def _add_horizontal_line(paragraph):
        """从docx_exporter.py复制的方法"""
        p = paragraph._p
        pPr = p.get_or_add_pPr()
        pBdr = OxmlElement('w:pBdr')
        bottom = OxmlElement('w:bottom')
        bottom.set(qn('w:val'), 'single')
        bottom.set(qn('w:sz'), '6')
        bottom.set(qn('w:space'), '1')
        bottom.set(qn('w:color'), '666666')
        pBdr.append(bottom)
        pPr.append(pBdr)
    
    p3 = doc.add_paragraph("测试段落3（完整方法）")
    _add_horizontal_line(p3)
    
    print(f"添加边框后的XML:\n{p3._p.xml}")
    
    # 检查边框
    pBdr_elem = p3._p.find('.//' + qn('w:pBdr'))
    print(f"\n是否找到pBdr元素: {pBdr_elem is not None}")
    if pBdr_elem is not None:
        print(f"pBdr元素的XML:\n{pBdr_elem.xml}")
    
    # 保存文档
    output_path = Path(__file__).parent / "data" / "exports" / "test_border2.docx"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    
    print("\n" + "=" * 60)
    print(f"文档已保存到: {output_path}")
    print("=" * 60)
    
    # 重新打开文档检查
    print("\n" + "=" * 60)
    print("重新打开文档检查（修正版）")
    print("=" * 60)
    
    doc2 = Document(str(output_path))
    
    for i, para in enumerate(doc2.paragraphs):
        # 使用修正版的方法检查边框
        pBdr_elem = para._p.find('.//' + qn('w:pBdr'))
        has_border = pBdr_elem is not None
        
        if para.text or has_border:
            print(f"段落 {i+1}: 文本='{para.text[:30] if para.text else '(空)'}...', 有边框={has_border}")
            if has_border:
                print(f"  pBdr XML: {pBdr_elem.xml}")


if __name__ == "__main__":
    test_add_horizontal_line()
