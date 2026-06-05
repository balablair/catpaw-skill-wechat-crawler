---
name: wechat-article-crawler
description: Use when you need to crawl WeChat public account articles — searching accounts via mp.weixin backend, fetching article lists by fakeid, downloading full article content, or extracting text/metadata from mp.weixin.qq.com URLs. Triggers when user says "爬公众号"、"抓微信文章"、"爬全文"、"搜狗搜微信"、"批量下载公众号"、"扒帖子"、"crawl wechat"、"scrape mp articles".
---

# 微信公众号文章爬取全链路

> 适配所有支持 Tool Use 的 AI Agent（Claude、GPT、Gemini、Cursor、Continue 等），也可单独作为命令行工具使用。

## 概述

从「搜索公众号」到「拿到可复用的文章全文 JSON」，三步完成：

1. **搜索账号** → 获取 `fakeid`（公众号唯一 ID）
2. **批量拉取文章列表** → 得到每篇文章的 `link`、`title`、时间戳等
3. **按 URL 下载全文** → 解析 `#js_content`，输出纯文本或 Markdown

---

## 快速参考

| 步骤 | 需要什么 | 得到什么 |
|------|---------|---------|
| 搜账号 | 公众号名 + cookie + token | `fakeid` |
| 拉列表 | `fakeid` + cookie + token | 文章 URL 列表 |
| 拉全文 | 文章 URL | 正文文本 / Markdown |
| 拿阅读数 | URL + `appmsg_token` + cookie | read_num、like_num |

---

## Step 1 — 获取 cookie 和 token（一次性手工）

登录 `https://mp.weixin.qq.com`，打开浏览器 DevTools → Network，随便点一个请求，从 Request Headers 中抄：

- `Cookie`: 整行复制
- `token`: URL 参数里的 `token=xxxxxxx`（纯数字）

**有效期**：cookie 通常 1-7 天，失效后重新登录抄一次。

---

## Step 2 — 搜索公众号，拿 fakeid

```python
import requests, json

TOKEN  = "你的token"
COOKIE = "你的完整cookie字符串"

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Cookie": COOKIE,
    "Referer": "https://mp.weixin.qq.com/",
})

def search_account(nickname):
    url = "https://mp.weixin.qq.com/cgi-bin/searchbiz"
    params = {
        "lang": "zh_CN", "f": "json", "token": TOKEN,
        "query": nickname, "count": "5",
        "action": "search_biz", "ajax": "1", "begin": "0",
    }
    data = session.get(url, params=params, timeout=15).json()
    if not data.get("list"):
        raise RuntimeError(f"找不到: {nickname}")
    acct = data["list"][0]
    print(f"fakeid={acct['fakeid']}  name={acct['nickname']}")
    return acct["fakeid"]

fakeid = search_account("小声比比")
```

---

## Step 3 — 批量拉文章列表

```python
import time, datetime

PAGE_SIZE = 5  # 每页最多5条，官方限制

def fetch_article_list(fakeid, begin=0):
    url = "https://mp.weixin.qq.com/cgi-bin/appmsg"
    params = {
        "lang": "zh_CN", "f": "json", "token": TOKEN,
        "fakeid": fakeid,
        "query": "", "begin": str(begin), "count": str(PAGE_SIZE),
        "type": "9", "action": "list_ex",
    }
    data = session.get(url, params=params, timeout=15).json()
    ret = data.get("base_resp", {}).get("ret", -1)
    if ret != 0:
        raise RuntimeError(f"API 报错 ret={ret}")
    return data.get("app_msg_list", []), data.get("app_msg_cnt", 0)

# 爬取前 N 篇
articles_meta = []
begin = 0
TARGET = 50  # 目标篇数

while len(articles_meta) < TARGET:
    page, total = fetch_article_list(fakeid, begin)
    if not page:
        break
    for item in page:
        articles_meta.append({
            "title":   item["title"],
            "link":    item["link"],
            "pub_ts":  item.get("update_time", 0),
            "pub_time": datetime.datetime.fromtimestamp(
                            item.get("update_time", 0)
                        ).strftime("%Y-%m-%d"),
        })
    begin += PAGE_SIZE
    time.sleep(8)  # ⚠️ 限速，别删

print(f"共获取 {len(articles_meta)} 篇，账号总计 {total} 篇")
```

---

## Step 4 — 按 URL 下载全文

```python
from bs4 import BeautifulSoup

def fetch_content(url):
    """返回纯文本正文，失败返回空字符串"""
    try:
        resp = requests.get(url, timeout=15, headers={
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                          "AppleWebKit/605.1.15"
        })
        soup = BeautifulSoup(resp.text, "html.parser")
        div = soup.find("div", id="js_content")
        return div.get_text("\n", strip=True) if div else ""
    except Exception as e:
        print(f"  ⚠️ 失败: {e}")
        return ""

# 批量下载
for art in articles_meta:
    art["content"] = fetch_content(art["link"])
    art["content_len"] = len(art["content"])
    time.sleep(3)  # 每篇间隔3秒

# 保存
with open("articles.json", "w", encoding="utf-8") as f:
    json.dump({"articles": articles_meta}, f, ensure_ascii=False, indent=2)
```

---

## 可选：获取阅读数 / 点赞数

需要额外抓包拿 `appmsg_token`（在手机微信里点开文章时抓包）：

```python
APPMSG_TOKEN = "从手机微信抓包获得"
MOBILE_COOKIE = "从手机微信抓包获得"

def read_like_num(article_url):
    params_raw = article_url.split("?")[1].split("&")
    p = {k.split("=")[0]: k.split("=")[1] for k in params_raw if "=" in k}
    data = {
        "__biz": p.get("__biz", ""),
        "mid": p.get("mid", ""),
        "sn": p.get("sn", ""),
        "idx": p.get("idx", "1"),
        "is_only_read": "1",
        "is_temp_url": "0",
        "appmsg_type": "9",
    }
    url = f"https://mp.weixin.qq.com/mp/getappmsgext?appmsg_token={APPMSG_TOKEN}&x5=0"
    headers = {
        "User-Agent": "Mozilla/5.0 AppleWebKit/537.36 Version/4.0 MQQBrowser/6.2 Mobile",
        "Cookie": MOBILE_COOKIE,
    }
    r = requests.post(url, headers=headers, data=data).json()
    stat = r.get("appmsgstat", {})
    return stat.get("read_num", 0), stat.get("like_num", 0)
```

---

## 输出格式 (articles.json)

```json
{
  "meta": {
    "account": "小声比比",
    "fakeid": "MzU5NzI4MDU2NA==",
    "total": 312,
    "crawl_time": "2026-06-05 10:00:00"
  },
  "articles": [
    {
      "title": "文章标题",
      "link": "https://mp.weixin.qq.com/s/...",
      "pub_ts": 1748966400,
      "pub_time": "2025-06-03",
      "content": "正文纯文本...",
      "content_len": 3200
    }
  ]
}
```

---

## 常见错误

| 错误 | 原因 | 解决 |
|------|------|------|
| `ret=200013` | cookie/token 过期 | 重新登录 mp.weixin.qq.com 抄新的 |
| `ret=200012` | 请求太频繁 | 加大 `time.sleep`，至少 8 秒/页 |
| `list=[]` 搜不到 | 公众号名字不对 | 改用公众号 ID (英文) 或先在网页版手动确认 |
| 正文为空 | 文章用了 JS 渲染 / 需要登录才能看 | 换 Playwright headless 模式请求 |
| `访问频繁` 验证码 | 短时间大量请求 | 停止爬取，等 30 分钟 |

---

## 注意事项

- **速率控制是关键**：列表接口 8s/页，正文接口 3s/篇，否则触发人机验证
- **cookie 只能本人账号使用**，不要共享，账号违规风险
- **公众号后台 API** (`cgi-bin/appmsg`) 是灰色接口，不是公开 API，仅用于个人研究用途
- 如文章需要登录可见，需带上登录态 cookie 才能拿到正文；否则 `#js_content` 为空
