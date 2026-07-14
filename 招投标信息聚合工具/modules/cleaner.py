"""
Content Cleaner Module
Handles HTML cleaning, noise removal, and deduplication.
"""
import re
from typing import List
from datetime import datetime
from bs4 import BeautifulSoup

from .scraper.base import BidItem


class ContentCleaner:
    """Cleans and deduplicates scraped bid items."""
    
    # Navigation/ads noise patterns
    NOISE_TEMPLATES = [
        "免责声明", "版权声明", "本站", "版权所有", "Copyright", 
        "联系我们", "关于我们", "友情链接", "网站地图", "广告服务",
        "客服热线", "技术支持", "举报电话", "邮箱", "地址：",
        "扫一扫", "二维码", "分享到", "点击下载", "免费注册",
        "会员登录", "立即注册", "忘记密码", "注册会员",
        "已有账号", "没有账号", "cookie", "隐私政策",
        "首页", "上一页", "下一页", "末页", "当前页",
        "浏览量", "点击量", "来源：", "责任编辑", "作者：",
    ]
    
    @staticmethod
    def clean_html(html_text: str) -> str:
        """Remove HTML tags and noise."""
        if not html_text:
            return ""
        
        # Parse HTML if it contains tags
        if "<" in html_text and ">" in html_text:
            soup = BeautifulSoup(html_text, "lxml")
            # Remove unwanted elements
            for tag in soup.select("script, style, iframe, noscript, meta, link, nav, footer, header, aside"):
                tag.decompose()
            text = soup.get_text(separator="\n")
        else:
            text = html_text
        
        # Clean up
        text = re.sub(r"\s+", " ", text)
        text = text.strip()
        
        return text
    
    @staticmethod
    def remove_noise(text: str) -> str:
        """Remove noise lines from content."""
        if not text:
            return ""
        
        lines = text.split("\n")
        clean_lines = []
        
        for line in lines:
            line = line.strip()
            if not line or len(line) < 4:
                continue
            
            # Check against noise templates
            is_noise = False
            for noise in ContentCleaner.NOISE_TEMPLATES:
                if noise in line:
                    is_noise = True
                    break
            
            if not is_noise:
                clean_lines.append(line)
        
        return "\n".join(clean_lines)
    
    @staticmethod
    def is_relevant(item: BidItem, keyword: str, region: str = "") -> bool:
        """Check if item is relevant to the search criteria."""
        content_text = f"{item.title} {item.content}".lower()
        keyword_lower = keyword.lower()
        
        # Check keyword present
        if keyword_lower and keyword_lower not in content_text:
            # Check if any part of the keyword matches (for multi-word keywords)
            kw_parts = re.split(r"[的与和]", keyword_lower)
            if not any(part.strip() and part.strip() in content_text for part in kw_parts if len(part.strip()) > 1):
                return False
        
        # Check region if specified
        if region and region not in content_text:
            return False
        
        return True
    
    @staticmethod
    def deduplicate(items: List[BidItem]) -> List[BidItem]:
        """Remove duplicate items based on title similarity."""
        unique = []
        seen_sigs = set()
        
        for item in items:
            # Create signature from first 30 chars of title
            sig = item.title[:30].strip()
            
            # Also try content signature
            if item.content:
                content_sig = re.sub(r"\s+", "", item.content[:60])
                sig = f"{sig}|{content_sig}"
            
            if sig not in seen_sigs:
                seen_sigs.add(sig)
                unique.append(item)
        
        return unique
    
    @staticmethod
    def clean_item(item: BidItem) -> BidItem:
        """Clean a single item."""
        item.content = ContentCleaner.remove_noise(item.content)
        item.content = ContentCleaner.clean_html(item.content)
        return item
    
    @staticmethod
    def process(items: List[BidItem], keyword: str, region: str = "") -> List[BidItem]:
        """Full processing pipeline: clean, filter, deduplicate."""
        print(f"[Cleaner] Processing {len(items)} items...")
        
        # Clean each item
        cleaned = [ContentCleaner.clean_item(item) for item in items]
        
        # Filter relevance
        filtered = [
            item for item in cleaned 
            if ContentCleaner.is_relevant(item, keyword, region)
        ]
        print(f"[Cleaner] After relevance filter: {len(filtered)} items")
        
        # Deduplicate
        deduped = ContentCleaner.deduplicate(filtered)
        print(f"[Cleaner] After dedup: {len(deduped)} items")
        
        return deduped
