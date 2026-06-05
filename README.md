# wechat-article-crawler

微信公众号文章全链路爬取工具。

搜索账号 → 批量拉文章列表 → 下载全文 → 输出 JSON，三步搞定。

适配所有支持 Tool Use 的 AI Agent（Claude Code、Cursor、Windsurf、Continue、Cline 等），也可以完全脱离 AI 单独作为命令行工具使用。

---

## 快速开始

### 1. 安装依赖

```bash
pip install requests beautifulsoup4
```

### 2. 获取凭证（一次性，5 分钟）

登录 [mp.weixin.qq.com](https://mp.weixin.qq.com)，打开浏览器 DevTools → Network，随便点一个请求，从 Request Headers 抄两个值：

- **Cookie**：整行复制（很长，完整复制）
- **token**：URL 参数里的纯数字，如 `token=1705903809`

> 有效期通常 1-7 天，失效后重新登录抄一次即可。

### 3. 运行

```bash
# 推荐：用环境变量传凭证，避免 token 出现在命令历史里
export WX_TOKEN="1705903809"
export WX_COOKIE="bizuin=xxx; data_ticket=xxx; ..."

python3 crawl_wechat.py --account "小声比比" --count 50 --output xiaosheng.json
```

也可以直接用参数传：

```bash
python3 crawl_wechat.py --account "AI产品阿颖" --count 30 \
  --token "1705903809" \
  --cookie "bizuin=xxx; data_ticket=xxx; ..."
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

## 给 AI Agent 使用

把 `SKILL.md` 放到你的 Agent 能读到的 skills/rules 目录，Agent 就能理解并执行整套爬取链路。

**Claude Code / claude.md**
```bash
mkdir -p ~/.claude/skills/wechat-article-crawler
curl -sL https://raw.githubusercontent.com/balablair/catpaw-skill-wechat-crawler/main/SKILL.md \
  -o ~/.claude/skills/wechat-article-crawler/SKILL.md
```

**Cursor / .cursorrules**
```bash
curl -sL https://raw.githubusercontent.com/balablair/catpaw-skill-wechat-crawler/main/SKILL.md \
  >> .cursorrules
```

**通用（任意支持系统提示的 Agent）**：直接把 `SKILL.md` 内容粘贴进 system prompt 或 context 即可。

---

## 常见错误

| 错误信息 | 原因 | 解决方法 |
|---------|------|---------|
| `Cookie/Token 已过期` | session 失效 | 重新登录 mp.weixin.qq.com 抄新凭证 |
| `找不到公众号` | 名称有误 | 先在网页版搜索确认准确名称 |
| 正文为空（0 字） | 文章需登录可见 / JS 渲染 | 带上登录态 cookie 重试 |
| 触发验证码 | 请求太快 | 脚本已内置限速，不要修改 sleep 值 |

---

## 注意

- 本工具调用的是微信公众号后台**非公开接口**，仅供个人研究用途
- Cookie 是个人凭证，**不要泄露或共享**
- 内置限速：列表接口 8s/页，正文接口 3s/篇，请勿删除，否则触发封禁
