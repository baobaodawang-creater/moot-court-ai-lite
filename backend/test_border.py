#!/usr/bin/env python3
"""测试边框添加功能的脚本"""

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
    print(f"添加边框前的XML:\n{p1._p.xml}")
    
    # 使用当前方法添加边框
    p = p1._p
    pPr = p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '6')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '666666')
    pBdr.append(bottom)
    pPr.append(pBdr)
    
    print(f"\n添加边框后的XML:\n{p1._p.xml}")
    
    # 检查是否有pBdr元素
    pBdr_found = p1._p.find(qn('w:pBdr'))
    print(f"\n是否找到pBdr元素: {pBdr_found is not None}")
    if pBdr_found is not None:
        print(f"pBdr元素的XML:\n{pBdr_found.xml}")
    
    # 添加一个空段落
    doc.add_paragraph()
    
    # 测试2：使用不同的方法
    print("\n" + "=" * 60)
    print("测试2：使用SubElement方法")
    print("=" * 60)
    
    p2 = doc.add_paragraph("测试段落2（SubElement方法）")
    
    from docx.oxml import SubElement
    
    p = p2._p
    pPr = p.get_or_add_pPr()
    
    # 使用SubElement创建pBdr
    pBdr = SubElement(pPr, qn('w:pBdr'))
    bottom = SubElement(pBdr, qn('w:bottom'))
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '12')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '000000')
    
    print(f"添加边框后的XML:\n{p2._p.xml}")
    
    # 检查是否有pBdr元素
    pBdr_found = p2._p.find(qn('w:pBdr'))
    print(f"\n是否找到pBdr元素: {pBdr_found is not None}")
    if pBdr_found is not None:
        print(f"pBdr元素的XML:\n{pBdr_found.xml}")
    
    # 添加一个空段落
    doc.add_paragraph()
    
    # 测试3：使用段落边框的另一种方式
    print("\n" + "=" * 60)
    print("测试3：使用完整的边框设置")
    print("=" * 60)
    
    p3 = doc.add_paragraph("测试段落3（完整边框）")
    
    p = p3._p
    pPr = p.get_or_add_pPr()
    
    # 创建pBdr元素
    pBdr = OxmlElement('w:pBdr')
    
    # 创建top边框
    top = OxmlElement('w:top')
    top.set(qn('w:val'), 'single')
    top.set(qn('w:sz'), '6')
    top.set(qn('w:space'), '1')
    top.set(qn('w:color'), '666666')
    pBdr.append(top)
    
    # 创建bottom边框
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '6')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '666666')
    pBdr.append(bottom)
    
    # 创建left边框
    left = OxmlElement('w:left')
    left.set(qn('w:val'), 'single')
    left.set(qn('w:sz'), '6')
    left.set(qn('w:space'), '1')
    left.set(qn('w:color'), '666666')
    pBdr.append(left)
    
    # 创建right边框
    right = OxmlElement('w:right')
    right.set(qn('w:val'), 'single')
    right.set(qn('w:sz'), '6')
    right.set(qn('w:space'), '1')
    right.set(qn('w:color'), '666666')
    pBdr.append(right)
    
    pPr.append(pBdr)
    
    print(f"添加边框后的XML:\n{p3._p.xml}")
    
    # 检查是否有pBdr元素
    pBdr_found = p3._p.find(qn('w:pBdr'))
    print(f"\n是否找到pBdr元素: {pBdr_found is not None}")
    if pBdr_found is not None:
        print(f"pBdr元素的XML:\n{pBdr_found.xml}")
    
    # 保存文档
    output_path = Path(__file__).parent / "data" / "exports" / "test_border.docx"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    
    print("\n" + "=" * 60)
    print(f"文档已保存到: {output_path}")
    print("=" * 60)
    
    # 重新打开文档检查
    print("\n" + "=" * 60)
    print("重新打开文档检查")
    print("=" * 60)
    
    doc2 = Document(str(output_path))
    
    for i, para in enumerate(doc2.paragraphs):
        if para.text:
            pBdr_found = para._p.find(qn('w:pBdr'))
            print(f"段落 {i+1}: 文本='{para.text[:30]}...', 有边框={pBdr_found is not None}")
            if pBdr_found is not None:
                print(f"  pBdr XML: {pBdr_found.xml}")


if __name__ == "__main__":
    test_add_horizontal_line()
