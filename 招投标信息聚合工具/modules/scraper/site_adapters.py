"""
Scraper: China Government Procurement Network (ccgp.gov.cn)
Government procurement website.
"""
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List, Optional
import time
import re
import urllib.parse

from .base import BaseScraper, BidItem
from config import USER_AGENT, REQUEST_TIMEOUT, DELAY_BETWEEN_REQUESTS


class CcgpScraper(BaseScraper):
    """Scraper for http://www.ccgp.gov.cn/"""
    
    def __init__(self):
        super().__init__()
        self.name = "中国政府采购网"
        self.base_url = "http://www.ccgp.gov.cn"
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        })
    
    def _fetch_search(self, keyword: str, page: int = 1) -> Optional[str]:
        """Fetch search results."""
        try:
            search_url = f"{self.base_url}/search/"
            params = {
                "key": keyword,
                "type": "bulletin",
                "page_no": page,
                "page_size": 20,
            }
            resp = self.session.get(
                search_url,
                params=params,
                timeout=REQUEST_TIMEOUT,
            )
            resp.encoding = "utf-8"
            if resp.status_code == 200:
                return resp.text
            return None
        except Exception as e:
            print(f"[{self.name}] Error: {e}")
            return None
    
    def search(self, keyword: str, region: str = "",
               max_pages: int = 2) -> List[BidItem]:
        """Search for bid/procurement notices."""
        results = []
        seen_titles = set()
        
        for page in range(1, max_pages + 1):
            print(f"[{self.name}] Fetching page {page}...")
            html = self._fetch_search(keyword, page)
            if not html:
                break
            
            soup = BeautifulSoup(html, "lxml")
            items = []
            
            # Try common list patterns
            for link in soup.select("ul.list li a, .v_list li a, .news-list li a, a[title]"):
                title = link.get_text(strip=True) or link.get("title", "")
                href = link.get("href", "")
                
                if not title or len(title) < 5:
                    continue
                
                # Find parent for time
                parent = link.parent
                time_text = ""
                time_el = parent.select_one("span, time, .time, em, small")
                if time_el:
                    time_text = time_el.get_text(strip=True)
                
                if href and not href.startswith("http"):
                    href = urllib.parse.urljoin(self.base_url, href)
                
                items.append({
                    "title": title,
                    "time": time_text,
                    "url": href,
                })
            
            if not items:
                print(f"[{self.name}] No items on page {page}")
                break
            
            for item in items:
                title = item["title"]
                if region and region not in title:
                    continue
                
                title_key = title[:50]
                if title_key in seen_titles:
                    continue
                seen_titles.add(title_key)
                
                bid_item = BidItem(
                    title=title,
                    publish_time=item.get("time", ""),
                    source=self.name,
                    source_url=item.get("url", ""),
                    detail_url=item.get("url", ""),
                )
                
                results.append(bid_item)
            
            time.sleep(DELAY_BETWEEN_REQUESTS)
        
        print(f"[{self.name}] Found {len(results)} items")
        return results


# For sites that require login, provide a scraper with login support
class OkcisScraper(BaseScraper):
    """Scraper for okcis.cn (招标采购导航网) - requires login for full access."""
    
    def __init__(self):
        super().__init__()
        self.name = "招标采购导航网"
        self.base_url = "https://www.okcis.cn"
        self.login_url = "https://www.okcis.cn/login"
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        })
        self.logged_in = False
    
    def login(self, username: str = "", password: str = "") -> bool:
        """Attempt login to okcis.cn."""
        try:
            # First get login page for CSRF token
            resp = self.session.get(self.login_url, timeout=REQUEST_TIMEOUT)
            resp.encoding = "utf-8"
            
            soup = BeautifulSoup(resp.text, "lxml")
            # Find CSRF token if present
            csrf = ""
            csrf_el = soup.select_one("input[name='csrf_token'], input[name='_token'], input[name='csrf']")
            if csrf_el:
                csrf = csrf_el.get("value", "")
            
            # If no credentials provided, just mark as visiting (free access)
            if not username:
                print(f"[{self.name}] No login credentials - using public access mode")
                self.logged_in = True  # Allow search even without login
                return True
            
            login_data = {
                "username": username,
                "password": password,
            }
            if csrf:
                login_data["csrf_token"] = csrf
            
            resp = self.session.post(
                self.login_url,
                data=login_data,
                timeout=REQUEST_TIMEOUT,
                allow_redirects=True,
            )
            
            self.logged_in = "login" not in resp.url.lower()
            print(f"[{self.name}] Login {'successful' if self.logged_in else 'failed'}")
            return self.logged_in
            
        except Exception as e:
            print(f"[{self.name}] Login error: {e}")
            self.logged_in = True  # Continue in public mode
            return True
    
    def search(self, keyword: str, region: str = "",
               max_pages: int = 2) -> List[BidItem]:
        """Search on okcis.cn."""
        if not self.logged_in:
            self.login()
        
        results = []
        seen_titles = set()
        
        try:
            search_url = f"{self.base_url}/search"
            # URL encode the keyword for GET params
            
            for page in range(1, max_pages + 1):
                print(f"[{self.name}] Fetching page {page}...")
                
                params = {
                    "keyword": keyword,
                    "type": "tender",
                    "page": page,
                }
                
                resp = self.session.get(
                    search_url,
                    params=params,
                    timeout=REQUEST_TIMEOUT,
                )
                resp.encoding = "utf-8"
                
                if resp.status_code != 200:
                    break
                
                soup = BeautifulSoup(resp.text, "lxml")
                items = []
                
                # Parse results
                for link in soup.select("a[href*='tender'], a[href*='detail'], .news-title a, .bid-title a, h3 a, h4 a"):
                    title = link.get_text(strip=True) or link.get("title", "")
                    href = link.get("href", "")
                    
                    if not title or len(title) < 5:
                        continue
                    if href and not href.startswith("http"):
                        href = urllib.parse.urljoin(self.base_url, href)
                    
                    # Find time near the link
                    time_text = ""
                    parent = link.parent
                    for i in range(3):
                        if parent:
                            time_el = parent.select_one("span.time, span.date, em, .date, small")
                            if time_el:
                                time_text = time_el.get_text(strip=True)
                                break
                            parent = parent.parent if parent.parent != parent else None
                    
                    items.append({
                        "title": title,
                        "time": time_text,
                        "url": href,
                    })
                
                if not items:
                    print(f"[{self.name}] No items on page {page}")
                    break
                
                for item in items:
                    title = item["title"]
                    if region and region not in title:
                        continue
                    
                    title_key = title[:50]
                    if title_key in seen_titles:
                        continue
                    seen_titles.add(title_key)
                    
                    bid_item = BidItem(
                        title=title,
                        publish_time=item.get("time", ""),
                        source=self.name,
                        source_url=item.get("url", ""),
                        detail_url=item.get("url", ""),
                    )
                    results.append(bid_item)
                
                time.sleep(DELAY_BETWEEN_REQUESTS)
                
        except Exception as e:
            print(f"[{self.name}] Search error: {e}")
        
        print(f"[{self.name}] Found {len(results)} items")
        return results
    
    def needs_login(self) -> bool:
        return True
