"""
Document Generator Module
Generates Word documents from bid items.
"""
import os
from datetime import datetime
from typing import List
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

from .scraper.base import BidItem
from config import OUTPUT_DIR


class DocumentGenerator:
    """Generates Word (.docx) documents from bid items."""
    
    @staticmethod
    def generate_filename(raw_query: str) -> str:
        """Generate filename from query and timestamp."""
        # Clean query for filename
        safe_query = raw_query.strip()
        # Remove illegal filename characters
        safe_query = "".join(c for c in safe_query if c.isalnum() or c in " _-，。")
        safe_query = safe_query[:50]  # Limit length
        
        now = datetime.now().strftime("%Y%m%d%H%M")
        filename = f"{safe_query}_{now}.docx"
        return filename
    
    @staticmethod
    def generate(items: List[BidItem], raw_query: str, 
                 keyword: str = "", region: str = "",
                 time_info: str = "") -> str:
        """Generate a Word document with bid items."""
        
        doc = Document()
        
        # Set default font
        style = doc.styles['Normal']
        style.font.name = '微软雅黑'
        style.font.size = Pt(10.5)
        style.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
        
        # === Title ===
        title_text = f"招投标信息汇总报告"
        title = doc.add_heading(title_text, level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # === Summary Info ===
        doc.add_paragraph("")
        info = doc.add_paragraph()
        info.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = info.add_run("查询信息")
        run.bold = True
        run.font.size = Pt(12)
        
        info_table = doc.add_table(rows=4, cols=2, style='Light Grid Accent 1')
        info_table.cell(0, 0).text = "查询内容"
        info_table.cell(0, 1).text = raw_query
        info_table.cell(1, 0).text = "关键词"
        info_table.cell(1, 1).text = keyword
        info_table.cell(2, 0).text = "区域"
        info_table.cell(2, 1).text = region if region else "全国"
        info_table.cell(3, 0).text = "时间范围"
        info_table.cell(3, 1).text = time_info if time_info else "不限"
        
        doc.add_paragraph("")
        
        # === Summary Statistics ===
        summary = doc.add_paragraph()
        run = summary.add_run("共检索到 {} 条相关招投标信息".format(len(items)))
        run.bold = True
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor(0, 102, 204)
        
        doc.add_paragraph("")
        
        if not items:
            doc.add_paragraph("未检索到符合条件的招投标信息。")
        else:
            # === Detailed List ===
            section_title = doc.add_paragraph()
            run = section_title.add_run("详细信息")
            run.bold = True
            run.font.size = Pt(12)
            
            for i, item in enumerate(items, 1):
                # Item number and title
                heading = doc.add_heading(f"{i}. {item.title}", level=2)
                
                # Info table for each item
                item_table = doc.add_table(rows=4, cols=2, style='Light Grid Accent 1')
                
                # Source
                item_table.cell(0, 0).text = "来源"
                item_table.cell(0, 1).text = item.source
                
                # Publish time
                item_table.cell(1, 0).text = "发布时间"
                item_table.cell(1, 1).text = item.publish_time if item.publish_time else "未知"
                
                # Source URL
                item_table.cell(2, 0).text = "来源链接"
                if item.source_url:
                    p = item_table.cell(2, 1).paragraphs[0]
                    run = p.add_run(item.source_url)
                    run.font.size = Pt(9)
                    run.font.color.rgb = RGBColor(0, 0, 204)
                else:
                    item_table.cell(2, 1).text = "无"
                
                # Detail URL
                item_table.cell(3, 0).text = "详情链接"
                if item.detail_url:
                    p = item_table.cell(3, 1).paragraphs[0]
                    run = p.add_run(item.detail_url)
                    run.font.size = Pt(9)
                    run.font.color.rgb = RGBColor(0, 0, 204)
                else:
                    item_table.cell(3, 1).text = "无"
                
                # Core content
                doc.add_paragraph("")
                content_heading = doc.add_paragraph()
                run = content_heading.add_run("核心内容：")
                run.bold = True
                
                if item.content:
                    content_text = item.content[:1500]  # Limit length
                    doc.add_paragraph(content_text)
                else:
                    doc.add_paragraph("暂无详细内容。")
                
                # Attachments
                if item.attachment_urls:
                    doc.add_paragraph("")
                    attach_heading = doc.add_paragraph()
                    run = attach_heading.add_run("附件链接：")
                    run.bold = True
                    for attach_url in item.attachment_urls:
                        p = doc.add_paragraph(attach_url)
                        p.runs[0].font.size = Pt(9)
                        p.runs[0].font.color.rgb = RGBColor(0, 0, 204)
                
                doc.add_paragraph("—" * 40)
        
        # === Footer ===
        doc.add_paragraph("")
        footer = doc.add_paragraph()
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = footer.add_run(f"生成时间：{datetime.now().strftime('%Y年%m月%d日 %H:%M')}")
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(128, 128, 128)
        
        # Save document
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        filename = DocumentGenerator.generate_filename(raw_query)
        filepath = os.path.join(OUTPUT_DIR, filename)
        doc.save(filepath)
        
        print(f"[DocGenerator] Document saved: {filepath}")
        return filepath
