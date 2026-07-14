"""
Scraper: China Bidding Public Service Platform (cebpubservice.com)
A major government-backed bidding information platform.
No login required for basic search.
"""
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List, Optional
import time
import re

from .base import BaseScraper, BidItem
from config import USER_AGENT, REQUEST_TIMEOUT, DELAY_BETWEEN_REQUESTS


class CebPubServiceScraper(BaseScraper):
    """Scraper for http://www.cebpubservice.com/"""
    
    def __init__(self):
        super().__init__()
        self.name = "中国招标投标公共服务平台"
        self.base_url = "http://www.cebpubservice.com"
        self.search_url = "http://www.cebpubservice.com/search/searchresult.shtml"
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        })
    
    def _fetch_page(self, keyword: str, page: int = 1) -> Optional[str]:
        """Fetch a search results page."""
        try:
            params = {
                "searchWord": keyword,
                "dataType": "tender",
                "pageSize": 20,
                "pageNum": page,
            }
            resp = self.session.get(
                self.search_url,
                params=params,
                timeout=REQUEST_TIMEOUT,
                allow_redirects=True,
            )
            resp.encoding = "utf-8"
            if resp.status_code == 200:
                return resp.text
            return None
        except Exception as e:
            print(f"[{self.name}] Error fetching page {page}: {e}")
            return None
    
    def _parse_list_page(self, html: str) -> List[dict]:
        """Parse search results from HTML."""
        items = []
        soup = BeautifulSoup(html, "lxml")
        
        # Try multiple common selectors
        result_containers = (
            soup.select(".search-result-list li"),
            soup.select(".list-content ul li"),
            soup.select("ul.list li"),
            soup.select(".news-list li"),
            soup.select("table tr"),
        )
        
        for container in result_containers:
            if container:
                for item in container:
                    parsed = self._parse_item(item)
                    if parsed:
                        items.append(parsed)
                break
        
        return items
    
    def _parse_item(self, element) -> Optional[dict]:
        """Parse a single list item."""
        try:
            # Find title link
            title_el = element.select_one("a[href]")
            if not title_el:
                return None
            
            title = title_el.get_text(strip=True)
            href = title_el.get("href", "")
            
            if not title or len(title) < 5:
                return None
            
            # Make absolute URL
            if href and not href.startswith("http"):
                href = self.base_url + href if href.startswith("/") else self.base_url + "/" + href
            
            # Find time
            time_text = ""
            time_el = element.select_one(".time, .date, span.time, span.date, em, .sub-info")
            if time_el:
                time_text = time_el.get_text(strip=True)
            
            # Find content snippet
            content = ""
            content_el = element.select_one(".desc, .summary, .abstract, p.desc, .content-text")
            if content_el:
                content = content_el.get_text(strip=True)
            
            if title:
                return {
                    "title": title,
                    "time": time_text,
                    "url": href,
                    "content": content,
                }
        except Exception:
            pass
        return None
    
    def _fetch_detail(self, url: str) -> Optional[str]:
        """Fetch detail page to get full content and attachments."""
        try:
            time.sleep(DELAY_BETWEEN_REQUESTS)
            resp = self.session.get(url, timeout=REQUEST_TIMEOUT)
            resp.encoding = "utf-8"
            if resp.status_code == 200:
                return resp.text
        except Exception as e:
            print(f"[{self.name}] Error fetching detail {url}: {e}")
        return None
    
    def search(self, keyword: str, region: str = "",
               max_pages: int = 2) -> List[BidItem]:
        """Search for bid info on cebpubservice."""
        results = []
        seen_titles = set()
        
        for page in range(1, max_pages + 1):
            print(f"[{self.name}] Fetching page {page} for '{keyword}'...")
            html = self._fetch_page(keyword, page)
            if not html:
                print(f"[{self.name}] No response for page {page}")
                break
            
            items = self._parse_list_page(html)
            if not items:
                print(f"[{self.name}] No items found on page {page}")
                # Try alternate search URL
                break
            
            for item in items:
                title = item.get("title", "")
                # Region filter
                if region and region not in title and region not in item.get("content", ""):
                    continue
                
                # Dedup by title
                title_key = title[:50]
                if title_key in seen_titles:
                    continue
                seen_titles.add(title_key)
                
                bid_item = BidItem(
                    title=title,
                    publish_time=item.get("time", ""),
                    source=self.name,
                    source_url=item.get("url", ""),
                    content=item.get("content", ""),
                    detail_url=item.get("url", ""),
                )
                
                # Try to get detail content
                if item.get("url"):
                    detail_html = self._fetch_detail(item["url"])
                    if detail_html:
                        self._parse_detail(detail_html, bid_item)
                
                results.append(bid_item)
            
            time.sleep(DELAY_BETWEEN_REQUESTS)
        
        print(f"[{self.name}] Found {len(results)} items")
        return results
    
    def _parse_detail(self, html: str, item: BidItem):
        """Parse detail page content."""
        try:
            soup = BeautifulSoup(html, "lxml")
            
            # Get main content
            content_el = (
                soup.select_one(".detail-content, .main-content, .content, .article-content, #content") or
                soup.select_one("div.news-content") or
                soup.select_one("div.main-text")
            )
            if content_el:
                # Remove script/style
                for tag in content_el.select("script, style, iframe"):
                    tag.decompose()
                item.content = content_el.get_text(strip=True)[:2000]
            
            # Find attachments
            for link in soup.select("a[href$='.pdf'], a[href$='.doc'], a[href$='.docx'], a[href$='.zip'], "
                                     "a[href*='download'], a[href*='annex'], a[href*='attachment']"):
                href = link.get("href", "")
                if href and not href.startswith("http"):
                    href = self.base_url + href if href.startswith("/") else self.base_url + "/" + href
                item.attachment_urls.append(href)
            
            # Try to parse publish date
            date_text = soup.get_text()
            date_match = re.search(r"(\d{4}[-/]\d{1,2}[-/]\d{1,2})", date_text)
            if date_match:
                try:
                    item.publish_date = datetime.strptime(date_match.group(1), "%Y-%m-%d")
                except ValueError:
                    try:
                        item.publish_date = datetime.strptime(date_match.group(1), "%Y/%m/%d")
                    except ValueError:
                        pass
                        
        except Exception as e:
            print(f"[{self.name}] Error parsing detail: {e}")
