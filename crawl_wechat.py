#!/usr/bin/env python3
# coding: utf-8
"""
微信公众号文章爬取脚本
用法: python3 crawl_wechat.py --account "公众号名称" --count 30 --output articles.json
依赖: pip install requests beautifulsoup4
"""

import argparse
import datetime
import json
import os
import time

import requests
from bs4 import BeautifulSoup

# ── 凭证（从 mp.weixin.qq.com 登录后 DevTools 抄） ──────────────────────────
TOKEN  = os.environ.get("WX_TOKEN", "")   # 也可以直接改这里
COOKIE = os.environ.get("WX_COOKIE", "")  # 也可以直接改这里
# ────────────────────────────────────────────────────────────────────────────

PAGE_SIZE = 5
DELAY_LIST = 8    # 列表接口：8秒/页
DELAY_CONTENT = 3 # 正文接口：3秒/篇


def make_session(cookie, token):
    s = requests.Session()
    s.headers.update({
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Cookie": cookie,
        "Referer": "https://mp.weixin.qq.com/",
    })
    s._token = token
    return s


def search_account(session, nickname):
    """搜索公众号，返回 (fakeid, real_name)"""
    url = "https://mp.weixin.qq.com/cgi-bin/searchbiz"
    params = {
        "lang": "zh_CN", "f": "json", "token": session._token,
        "query": nickname, "count": "5",
        "action": "search_biz", "ajax": "1", "begin": "0",
    }
    data = session.get(url, params=params, timeout=15).json()
    ret = data.get("base_resp", {}).get("ret", -1)
    if ret == 200003:
        raise RuntimeError("❌ Cookie/Token 已过期，请重新从 mp.weixin.qq.com 获取")
    if ret != 0:
        raise RuntimeError(f"❌ 搜索失败 ret={ret}: {data.get('base_resp',{}).get('err_msg')}")
    accounts = data.get("list", [])
    if not accounts:
        raise RuntimeError(f"❌ 找不到公众号「{nickname}」，请确认名称是否正确")
    acct = accounts[0]
    print(f"✅ 找到账号: {acct['nickname']}  fakeid={acct['fakeid']}  alias={acct.get('alias','')}")
    return acct["fakeid"], acct["nickname"]


def fetch_article_list(session, fakeid, begin=0):
    """拉一页文章列表（最多5条）"""
    url = "https://mp.weixin.qq.com/cgi-bin/appmsg"
    params = {
        "lang": "zh_CN", "f": "json", "token": session._token,
        "fakeid": fakeid,
        "query": "", "begin": str(begin), "count": str(PAGE_SIZE),
        "type": "9", "action": "list_ex",
    }
    data = session.get(url, params=params, timeout=15).json()
    ret = data.get("base_resp", {}).get("ret", -1)
    if ret != 0:
        raise RuntimeError(f"❌ 列表接口报错 ret={ret}")
    return data.get("app_msg_list", []), data.get("app_msg_cnt", 0)


def fetch_content(url):
    """下载文章正文，返回纯文本"""
    try:
        resp = requests.get(url, timeout=15, headers={
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                          "AppleWebKit/605.1.15"
        })
        soup = BeautifulSoup(resp.text, "html.parser")
        div = soup.find("div", id="js_content")
        return div.get_text("\n", strip=True) if div else ""
    except Exception as e:
        print(f"  ⚠️  正文获取失败: {e}")
        return ""


def run(account, count, output, cookie, token):
    if not cookie or not token:
        print("❌ 缺少凭证！请设置环境变量 WX_TOKEN 和 WX_COOKIE，")
        print("   或直接修改脚本顶部的 TOKEN / COOKIE 变量。")
        print("   获取方式：登录 https://mp.weixin.qq.com → DevTools → Network → 任意请求")
        return

    session = make_session(cookie, token)

    print(f"\n🔍 搜索「{account}」...")
    fakeid, real_name = search_account(session, account)

    print(f"\n📋 开始拉取文章列表，目标 {count} 篇...")
    articles = []
    begin = 0
    total_api = 0

    while len(articles) < count:
        print(f"  第 {begin // PAGE_SIZE + 1} 页 (begin={begin})...", end=" ", flush=True)
        page, total_api = fetch_article_list(session, fakeid, begin)
        if not page:
            print("已无更多文章")
            break
        for item in page:
            if len(articles) >= count:
                break
            pub_ts = item.get("update_time", 0)
            articles.append({
                "title":    item.get("title", ""),
                "link":     item.get("link", ""),
                "pub_ts":   pub_ts,
                "pub_time": datetime.datetime.fromtimestamp(pub_ts).strftime("%Y-%m-%d") if pub_ts else "",
                "digest":   item.get("digest", ""),
                "author":   item.get("author_name", ""),
            })
        print(f"已累计 {len(articles)} 篇")
        begin += PAGE_SIZE
        if len(articles) < count:
            print(f"  ⏳ 限速等待 {DELAY_LIST}s...")
            time.sleep(DELAY_LIST)

    print(f"\n✍️  下载正文，共 {len(articles)} 篇...")
    for i, art in enumerate(articles, 1):
        print(f"  [{i}/{len(articles)}] {art['title'][:40]}...", end=" ", flush=True)
        art["content"] = fetch_content(art["link"])
        art["content_len"] = len(art["content"])
        print(f"({art['content_len']} 字)")
        if i < len(articles):
            time.sleep(DELAY_CONTENT)

    result = {
        "meta": {
            "account":    real_name,
            "fakeid":     fakeid,
            "total_api":  total_api,
            "crawled":    len(articles),
            "crawl_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        },
        "articles": articles,
    }

    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    with open(output, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    has_content = sum(1 for a in articles if a["content_len"] > 0)
    print(f"\n🎉 完成！{len(articles)} 篇（{has_content} 篇有正文）→ {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="微信公众号文章爬取工具")
    parser.add_argument("--account", required=True, help="公众号名称，如「小声比比」")
    parser.add_argument("--count",   type=int, default=30, help="爬取篇数（默认30）")
    parser.add_argument("--output",  default="articles.json", help="输出文件路径")
    parser.add_argument("--token",   default=TOKEN,  help="mp.weixin.qq.com 的 token")
    parser.add_argument("--cookie",  default=COOKIE, help="mp.weixin.qq.com 的 cookie")
    args = parser.parse_args()

    run(
        account=args.account,
        count=args.count,
        output=args.output,
        cookie=args.cookie,
        token=args.token,
    )
