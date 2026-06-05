# 🦐 wechat-article-crawler

微信公众号文章全链路爬取工具，支持：搜索账号 → 批量拉文章列表 → 下载全文 → 输出 JSON。

也是一个 [CatPaw](https://catpaw.app) Skill，AI 直接识别并使用。

---

## 快速开始

### 1. 安装依赖

```bash
pip install requests beautifulsoup4
```

### 2. 获取凭证（一次性）

登录 [mp.weixin.qq.com](https://mp.weixin.qq.com)，打开浏览器 DevTools → Network，随便点一个请求，从 Request Headers 抄：

- `Cookie`：整行复制（很长）
- `token`：URL 参数里的纯数字，如 `token=1705903809`

### 3. 运行

```bash
# 方式一：环境变量（推荐，避免 token 泄漏）
export WX_TOKEN="1705903809"
export WX_COOKIE="bizuin=xxx; data_ticket=xxx; ..."
python3 crawl_wechat.py --account "小声比比" --count 50 --output xiaosheng.json

# 方式二：命令行参数
python3 crawl_wechat.py --account "AI产品阿颖" --count 30 --token "1705903809" --cookie "bizuin=xxx..."
```

### 4. 输出格式

```json
{
  "meta": {
    "account": "AI产品阿颖",
    "fakeid": "Mzg5Mjc3MjIyMA==",
    "total_api": 3619,
    "crawled": 30,
    "crawl_time": "2026-06-05 10:00:00"
  },
  "articles": [
    {
      "title": "文章标题",
      "link": "https://mp.weixin.qq.com/s/...",
      "pub_time": "2026-06-04",
      "content": "正文纯文本...",
      "content_len": 3566
    }
  ]
}
```

---

## 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--account` | 公众号名称（必填） | - |
| `--count` | 爬取篇数 | 30 |
| `--output` | 输出文件路径 | `articles.json` |
| `--token` | mp.weixin.qq.com token | 环境变量 `WX_TOKEN` |
| `--cookie` | mp.weixin.qq.com cookie | 环境变量 `WX_COOKIE` |

---

## 常见错误

| 错误 | 原因 | 解决 |
|------|------|------|
| `Cookie/Token 已过期` | session 失效（1-7天） | 重新登录 mp.weixin.qq.com 抄新凭证 |
| `找不到公众号` | 名称有误 | 先在网页版确认准确名称 |
| 正文为空（0字） | 需登录才能看 / JS渲染 | 带上登录态 cookie 重试 |
| 请求被限流 | 太快 | 脚本已内置限速，不要修改 sleep 值 |

---

## 作为 CatPaw Skill 安装

```bash
mkdir -p ~/.catpaw/skills/wechat-article-crawler
curl -sL https://raw.githubusercontent.com/balablair/catpaw-skill-wechat-crawler/main/SKILL.md \
  -o ~/.catpaw/skills/wechat-article-crawler/SKILL.md
```

安装后，在 CatPaw 里说「帮我爬一下 XX 公众号」，AI 会自动加载这套链路。

---

## 注意事项

- 本工具使用微信公众号后台的**非公开接口**，仅供个人研究用途
- Cookie 属于个人凭证，**不要泄露或共享**
- 请求间隔已内置（列表 8s/页，正文 3s/篇），请勿删除，否则触发人机验证
