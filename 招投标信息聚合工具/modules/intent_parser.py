"""
Intent Parser Module
Parses natural language queries into structured search parameters.
Supports: keyword, region, time_range, frequency, time_point
"""
import re
import json
from datetime import datetime, timedelta


class ParsedIntent:
    """Structured result of intent parsing."""
    
    def __init__(self, raw_query: str, keyword: str = "", region: str = "",
                 time_range: tuple = None, frequency: str = None,
                 time_point: str = None):
        self.raw_query = raw_query
        self.keyword = keyword          # e.g. "服务器", "充电桩"
        self.region = region            # e.g. "安徽", "上海"
        self.time_range = time_range    # (start_date, end_date) as datetime or None
        self.frequency = frequency      # "daily", "weekly", None
        self.time_point = time_point    # "09:00", "14:30", etc.
    
    def to_dict(self):
        return {
            "keyword": self.keyword,
            "region": self.region,
            "time_range_start": self.time_range[0].isoformat() if self.time_range and self.time_range[0] else None,
            "time_range_end": self.time_range[1].isoformat() if self.time_range and self.time_range[1] else None,
            "frequency": self.frequency,
            "time_point": self.time_point,
            "raw_query": self.raw_query,
        }


# Chinese province/city keywords
REGIONS = {
    "北京", "天津", "上海", "重庆",
    "河北", "山西", "辽宁", "吉林", "黑龙江",
    "江苏", "浙江", "安徽", "福建", "江西", "山东",
    "河南", "湖北", "湖南", "广东", "海南",
    "四川", "贵州", "云南", "陕西", "甘肃", "青海",
    "台湾", "广西", "内蒙古", "西藏", "宁夏", "新疆",
    "香港", "澳门",
    # Major cities
    "深圳", "广州", "杭州", "成都", "武汉", "南京",
    "苏州", "宁波", "青岛", "大连", "厦门", "郑州",
    "长沙", "合肥", "西安", "昆明",
}

# Time unit patterns
TIME_PATTERNS = [
    (r"最近(\d+)个?月", lambda m: ("recent_months", int(m.group(1)))),
    (r"近(\d+)个?月", lambda m: ("recent_months", int(m.group(1)))),
    (r"过去(\d+)个?月", lambda m: ("recent_months", int(m.group(1)))),
    (r"最近(\d+)天", lambda m: ("recent_days", int(m.group(1)))),
    (r"近(\d+)天", lambda m: ("recent_days", int(m.group(1)))),
    (r"过去(\d+)天", lambda m: ("recent_days", int(m.group(1)))),
    (r"(\d{4})年(\d{1,2})月", lambda m: ("specific_month", int(m.group(1)), int(m.group(2)))),
    (r"(\d{4})年", lambda m: ("specific_year", int(m.group(1)))),
    (r"今年", lambda m: ("specific_year", datetime.now().year)),
    (r"本月", lambda m: ("specific_month", datetime.now().year, datetime.now().month)),
    (r"上个月", lambda m: {
        "type": "specific_month",
        "year": (datetime.now().replace(day=1) - timedelta(days=1)).year,
        "month": (datetime.now().replace(day=1) - timedelta(days=1)).month,
    }),
]

# Frequency patterns
FREQUENCY_PATTERNS = [
    (r"每天.*?(\d{1,2})[点:：](\d{0,2})", lambda m: ("daily", f"{int(m.group(1)):02d}:{m.group(2) or '00':0>2s}")),
    (r"每天.*?(\d{1,2})[点:：]", lambda m: ("daily", f"{int(m.group(1)):02d}:00")),
    (r"每日.*?(\d{1,2})[点:：](\d{0,2})", lambda m: ("daily", f"{int(m.group(1)):02d}:{m.group(2) or '00':0>2s}")),
    (r"每日.*?(\d{1,2})[点:：]", lambda m: ("daily", f"{int(m.group(1)):02d}:00")),
    (r"每天早上(\d{1,2})[点:：](\d{0,2})", lambda m: ("daily", f"{int(m.group(1)):02d}:{m.group(2) or '00':0>2s}")),
    (r"每天早上(\d{1,2})[点:：]", lambda m: ("daily", f"{int(m.group(1)):02d}:00")),
    (r"每周.*?(\d{1,2})[点:：](\d{0,2})", lambda m: ("weekly", f"{int(m.group(1)):02d}:{m.group(2) or '00':0>2s}")),
    (r"每周.*?(\d{1,2})[点:：]", lambda m: ("weekly", f"{int(m.group(1)):02d}:00")),
    (r"今天.*?(\d{1,2})[点:：](\d{0,2})", lambda m: ("once_today", f"{int(m.group(1)):02d}:{m.group(2) or '00':0>2s}")),
    (r"今天.*?(\d{1,2})[点:：]", lambda m: ("once_today", f"{int(m.group(1)):02d}:00")),
]


def compute_time_range(match_type, *args):
    """Convert parsed time pattern to (start_date, end_date) tuple."""
    now = datetime.now()
    
    if match_type == "recent_months":
        months = args[0]
        start = now - timedelta(days=months * 30)
        return (start, now)
    elif match_type == "recent_days":
        days = args[0]
        start = now - timedelta(days=days)
        return (start, now)
    elif match_type == "specific_month":
        year, month = args[0], args[1]
        start = datetime(year, month, 1)
        if month == 12:
            end = datetime(year + 1, 1, 1) - timedelta(days=1)
        else:
            end = datetime(year, month + 1, 1) - timedelta(days=1)
        return (start, end)
    elif match_type == "specific_year":
        year = args[0]
        start = datetime(year, 1, 1)
        end = datetime(year, 12, 31)
        return (start, end)
    return None


def extract_keyword(query: str, region: str) -> str:
    """Extract the core keyword from a query after removing known patterns."""
    # Remove known patterns
    text = query
    
    # Remove time patterns
    for pattern, _ in TIME_PATTERNS:
        text = re.sub(pattern, "", text)
    
    # Remove frequency patterns
    for pattern, _ in FREQUENCY_PATTERNS:
        text = re.sub(pattern, "", text)
    
    # Remove region
    if region:
        text = text.replace(region, "")
    
    # Remove common noisy words/phrases
    noise_words = [
        "的", "关于", "与", "和", "给", "请", "帮", "把", "我",
        "汇总后", "发送", "都", "有", "哪些", "什么", "相关",
        "区域", "省内", "省", "市内", "市", "县内", "县",
        "信息", "公告", "招标", "投标", "采购",
        "让", "在", "里面", "中", "里", "啊", "吧",
        "然后", "之后", "以及", "或",
    ]
    for w in noise_words:
        text = text.replace(w, " ")
    
    # Clean up whitespace and punctuation
    text = re.sub(r"[，。！？、；：""''【】（）(){}…\s]+", " ", text)
    text = text.strip()
    
    # If too long, take the shortest meaningful segment
    parts = [p.strip() for p in text.split() if p.strip() and len(p.strip()) >= 2]
    
    if not parts:
        # Fallback: extract from original query using simple heuristics
        candidates = re.findall(r"[\u4e00-\u9fff]{2,6}", query)
        candidates = [c for c in candidates if c not in noise_words and c not in REGIONS]
        if candidates:
            # Take the one with broadest coverage / most likely to be a product term
            return candidates[-1] if len(candidates) <= 3 else candidates[-1]
        return "招标"
    
    # Join parts, take the most meaningful ones (prefer shorter, noun-like phrases)
    filtered = [p for p in parts if len(p) <= 8 and len(p) >= 2]
    if not filtered:
        filtered = parts
    
    keyword = "".join(filtered)
    # If too long, take the last segment
    if len(keyword) > 10:
        keyword = keyword[-10:]
    
    return keyword


def parse_intent(query: str) -> ParsedIntent:
    """Parse a natural language query into structured intent."""
    
    intent = ParsedIntent(raw_query=query)
    
    # 1. Extract region
    found_region = ""
    for region in sorted(REGIONS, key=len, reverse=True):
        if region in query:
            found_region = region
            break
    intent.region = found_region
    
    # 2. Extract time range
    for pattern, handler in TIME_PATTERNS:
        m = re.search(pattern, query)
        if m:
            if pattern == r"上个月":
                result = handler(m)
                if isinstance(result, dict):
                    tr = compute_time_range("specific_month", result["year"], result["month"])
                    intent.time_range = tr
            else:
                result = handler(m)
                if isinstance(result, tuple):
                    tr = compute_time_range(result[0], *result[1:])
                    intent.time_range = tr
            break
    
    # 3. Extract frequency
    for pattern, handler in FREQUENCY_PATTERNS:
        m = re.search(pattern, query)
        if m:
            freq_type, time_str = handler(m)
            intent.frequency = freq_type if freq_type in ("daily", "weekly") else None
            if freq_type == "once_today":
                intent.frequency = None  # not recurring
                intent.time_point = time_str
            else:
                intent.time_point = time_str
            break
    
    # 4. Extract keyword
    intent.keyword = extract_keyword(query, found_region)
    
    print(f"[IntentParser] Query: '{query}' -> Keyword: '{intent.keyword}', Region: '{intent.region}', "
          f"Time: {intent.time_range}, Freq: {intent.frequency}, TimePoint: {intent.time_point}")
    
    return intent


# Quick test
if __name__ == "__main__":
    tests = [
        "最近1个月的安徽省区域内的服务器招标信息都有哪些",
        "2026年4月份的上海区域内的充电桩招标信息都有哪些",
        "最近3个月的上海区域内的充电桩招标信息都有哪些，请汇总后每天9:00发送给我",
        "2026年4月份上海的充电桩招标信息都有哪些，请汇总后今天9:00发送给我",
        "2026年4月份北京充电桩相关的招标信息都有哪些",
    ]
    for t in tests:
        result = parse_intent(t)
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        print("---")
