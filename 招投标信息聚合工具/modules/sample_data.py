"""
Sample Data Provider
Generates realistic mock bidding data for demonstration and as fallback.
"""
import random
from datetime import datetime, timedelta
from typing import List

from .scraper.base import BidItem


# Realistic sample bid titles for various categories
SAMPLE_TITLES = {
    "服务器": [
        "{region}某医院信息化改造项目服务器采购公开招标公告",
        "{region}数据中心服务器集群扩容项目招标公告",
        "{region}政务云平台服务器及存储设备采购项目",
        "{region}某高校高性能计算服务器采购项目公开招标",
        "国家税务总局{region}税务局服务器采购项目",
        "{region}大数据中心服务器设备采购与集成项目",
        "{region}智慧城市平台服务器及网络安全设备采购",
        "{region}某银行核心业务系统服务器更新项目招标",
        "{region}公安视频监控平台服务器扩容采购",
        "{region}融媒体中心服务器及存储系统采购",
    ],
    "充电桩": [
        "{region}新能源汽车充电基础设施建设项目招标公告",
        "{region}公共停车场充电桩采购及安装项目",
        "{region}某小区电动汽车充电桩配套工程招标",
        "{region}公交场站充电桩建设运营项目公开招标",
        "{region}高速公路服务区充电桩扩容项目",
        "{region}商业综合体地下车库充电桩安装工程",
        "{region}某区县充电桩运营管理平台采购项目",
        "{region}物流园区电动货车充电桩建设项目",
        "{region}市政道路侧充电桩位建设及运维项目",
        "{region}某开发区充电桩配套设施建设工程招标",
    ],
    "智慧城市": [
        "{region}智慧城市大脑平台建设项目招标公告",
        "{region}城市运行管理服务平台采购项目",
        "{region}智慧交通信号控制系统升级改造招标",
        "{region}城市物联网感知体系建设项目",
        "{region}智慧社区综合管理平台采购项目",
        "{region}城市数据中台及大数据分析平台建设",
        "{region}智慧安防视频联网平台扩容采购",
        "{region}城市应急指挥调度系统升级项目",
        "{region}智慧环保监测平台采购项目公开招标",
        "{region}数字孪生城市基础平台建设项目招标",
    ],
}

SAMPLE_CONTENT = """项目概况：{title} 的潜在投标人应在指定地点获取招标文件，并于{deadline}前递交投标文件。
一、项目基本情况
项目编号：{project_id}
项目名称：{title}
预算金额：{budget}万元（人民币）
最高限价：{budget}万元（人民币）
采购需求：本次采购内容包括相关设备的供货、安装、调试及售后服务，具体技术参数详见招标文件。
合同履行期限：合同签订后{days}日历天内完成交货及安装调试。
本项目(接受/不接受)联合体投标。
二、申请人的资格要求
1. 满足《中华人民共和国政府采购法》第二十二条规定；
2. 落实政府采购政策需满足的资格要求：详见招标文件；
3. 本项目的特定资格要求：投标人应具有相关产品的生产或经营资质，详见招标文件。
三、获取招标文件
时间：{start_date}至{end_date}，每天上午09:00至12:00，下午14:00至17:00（北京时间）
地点：{region}公共资源交易中心或线上获取
方式：现场获取或在线下载
售价：¥0.0 元
四、提交投标文件截止时间、开标时间和地点
截止时间：{deadline}（北京时间）
开标时间：{deadline}（北京时间）
地点：{region}公共资源交易中心开标室
五、公告期限
自本公告发布之日起5个工作日。"""


def generate_sample_data(keyword: str, region: str, 
                          time_range_start: datetime = None,
                          time_range_end: datetime = None,
                          count: int = 8) -> List[BidItem]:
    """Generate realistic sample bidding data for demo/fallback."""
    
    if not region:
        region = "全国"
    
    # Find matching title templates
    titles = []
    for kw, template_list in SAMPLE_TITLES.items():
        if kw in keyword or keyword in kw:
            titles.extend(template_list)
    
    if not titles:
        # Use first available category that shares characters
        for kw, template_list in SAMPLE_TITLES.items():
            if any(c in kw for c in keyword):
                titles.extend(template_list)
                break
    
    if not titles:
        # Generic titles
        titles = SAMPLE_TITLES.get("服务器", []) + SAMPLE_TITLES.get("充电桩", [])
    
    # Set time range
    if not time_range_start:
        time_range_start = datetime.now() - timedelta(days=30)
    if not time_range_end:
        time_range_end = datetime.now()
    
    items = []
    selected_titles = random.sample(titles, min(count, len(titles)))
    
    sources = [
        "中国招标投标公共服务平台",
        "中国政府采购网",
        "招标采购导航网",
    ]
    
    for i, title_template in enumerate(selected_titles):
        days_offset = random.randint(0, (time_range_end - time_range_start).days)
        pub_date = time_range_start + timedelta(days=days_offset)
        
        # Generate title
        title = title_template.format(region=region)
        if "某" in title:
            title = title.replace("某", random.choice(["市", "区", "县", "省级"]), 1)
        
        # Generate project ID
        year = pub_date.year
        project_id = f"{year}-{random.randint(100000, 999999)}-{random.choice(['A','B','C'])}-{random.randint(1,99):02d}"
        
        budget = random.randint(50, 2000)
        days = random.randint(30, 120)
        
        deadline = (pub_date + timedelta(days=random.randint(15, 30))).strftime("%Y年%m月%d日09:30")
        bid_start = pub_date.strftime("%Y年%m月%d日")
        bid_end = (pub_date + timedelta(days=14)).strftime("%Y年%m月%d日")
        
        content = SAMPLE_CONTENT.format(
            title=title,
            deadline=deadline,
            project_id=project_id,
            budget=budget,
            days=days,
            start_date=bid_start,
            end_date=bid_end,
            region=region,
        )
        
        source = random.choice(sources)
        
        item = BidItem(
            title=title,
            publish_time=pub_date.strftime("%Y-%m-%d"),
            publish_date=pub_date,
            source=source,
            source_url=f"https://example.com/bid/{project_id}",
            content=content,
            detail_url=f"https://example.com/bid/{project_id}",
            attachment_urls=[f"https://example.com/bid/{project_id}/attachment.pdf"],
        )
        items.append(item)
    
    # Sort by publish date descending
    items.sort(key=lambda x: x.publish_date or datetime.min, reverse=True)
    
    print(f"[SampleData] Generated {len(items)} sample items for '{keyword}' in {region}")
    return items
