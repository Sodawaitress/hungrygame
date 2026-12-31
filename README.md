# Hunger Game（心动公司）

每天自己更新的求职页：读公司公开的招聘数据，算出谁新开、谁关了，生成一个网页。

要做什么、做到哪：[PRODUCT.md](PRODUCT.md)。

## 东西在哪

一天的流程就是文件夹的顺序：去外面拿（sources）→ 读懂（reading）→ 写短句（writing）→ 拼成网页（page）。

| 文件夹 | 做什么 |
|---|---|
| `hunger/sources/` | 去外面拿数据 |
| `hunger/reading/` | 用规则读懂广告，不用 AI |
| `hunger/writing/` | 让开源模型写短句，再按规则核对 |
| `hunger/page/` | 算好数据，拼成 `site/index.html`，再检查 |
| `web/` | 网页本身：`scripts/` 会动的，`styles/` 长相，`parts.json` 是拼接的顺序 |
| `local/` | 本地版：你的记录进电脑上的 PostgreSQL |
| `data/` | 每天的结果，机器写的，不要手改 |
| `tests/` | 故意弄坏来试，不联网 |
| `ai/` | AI 任务的接口设计，还没接上 |
| `projects/` | 项目指南里的程序，`stock/` 是 C# 库存小系统 |

### 去外面拿 `hunger/sources/`

- `company_feeds.py` 抓公司公开的岗位。抓不到就留着上一份好的并标明；数量突然塌掉，先等第二天确认；关掉的当天撤下。
- `industry_numbers.py` 抓 Stats NZ 的行业岗位数。
- `scouted_links.py` 每天复查侦察来的链接还在不在，连续两天说关了才算关。顺便读页面上写的截止日（`reading/closing_day.py`），过了就下架，延期了就放回来。不碰 SEEK 和 LinkedIn，页面上写明哪天看到的，21 天后撤下。
- `casual_work.py` Chips：摘果、包装、餐饮、酒店、建筑。读 PickNZ、seasonaljobs 的网站地图和 Accor 的公开接口，只读新的页面。
- `unusual_work.py` Champignon：艺术驻地、委托创作、护林小屋志愿者。每天读 patronage.nz 的公开接口，手写的几条每天去官网看是否还开着。
- `job_moves.py` 岗位的进出账本。`data/moves.jsonl` 只加不改，重放一遍必须正好等于现在开着的岗位，对不上当天就报错。每次离开都写明原因。
- 根目录的 `scout_export.py` 在私人仓库那边跑，从每日求职侦察里只取岗位、公司、城市、链接、截止日，写成 `data/scout.json`。

### 读懂 `hunger/reading/`

- `demands.py` 广告要什么，每条都是原话。`ad_facts.py` 技能、级别、谁能申请。`employer.py` 公司怎么说自己。

### 写短句 `hunger/writing/`

- `job_lines.py` 给每个广告写短句（网上用 Groq 的 GPT-OSS 120B，下架了会自动换备用的；本机用 Ollama）。词和数字必须在广告里出现过，签证、国籍、薪水不让它写。只写新广告。
- `employer_line.py` 从广告里挑一句原话做开场。模型只能指第几句，不能自己写。

### 拼成网页 `hunger/page/`

- `build.py` 生成网页。还没写到的岗位也会上，只列事实。`plates.py` 先猜每个岗位是哪盘菜，网页上自己贴的标签优先。
- `companies.py` 公司介绍（手写）。`project_guide.py` 项目指南（手写），代码从 `projects/` 里跑过测试的程序直接截取。
- `check.py` 网页有问题就不上线；加 `--health`，有东西悄悄停更就报错，GitHub 会发邮件。

## 怎么跑

- 做一页：`python -m hunger.page.build`，再 `python -m hunger.page.check`。别的也一样，把斜杠换成点。
- 本地版：`pip install -r local/requirements.txt`，`python local/app.py`，打开 http://localhost:8090 。`app.py` 管网址，`database.py` 管存取，`papers.py` 管信和简历，`forage.py` 管找词，`outside.py` 管外面的门（图书馆活动、真人的信、自己找到的链接）。
- 让本地版一直开着（Mac）：`local/always_on.sh install`，开机自己启动，停了自己重开。`restart` 重开并更新，`off` 关掉，`log` 看记录。
- 测试：`python tests/drill.py`（每天的流程），`python tests/test_app.py`（数据库），`python tests/test_forage.py`（找词、开场原话），`python tests/test_outside.py`（外面的门）。

## 怎么改才不会乱

- 改完跑 `ruff format .` 和 `npx prettier --write web`，排版不用自己管。
- 一个函数只做一件事：Python 不超过 40 句，网页脚本不超过 120 行。名字用看得懂的英文，不用一个字母。
- 新的脚本要写进 `web/parts.json`，不然不会进网页。
- 以上都由 `.github/workflows/tidy.yml` 每次提交时查，乱了会发邮件，但不耽误当天的岗位更新。

## 每天自动的

- `daily.yml` 每天跑两次，第二次是补漏。`watchdog.yml` 傍晚看线上的网页是不是今天的，不是就补跑一次并发邮件。`stock.yml` 在 SQLite 和 SQL Server 上各测一遍库存程序。

加一家公司：在 `companies.json` 写上它的招聘系统，再在 `hunger/page/companies.py` 写介绍，或只在 `BARE` 里写名字和网站。

只存从广告里提取的事实、短句和链接，不存广告全文。线上要在仓库的 Secrets 里放 `GROQ_API_KEY`，和股票网页同名。不抓 SEEK。

不会自动更新的：公司介绍、移民局认证雇主名单和时薪门槛（移民局不让程序读），页面上写着查的日期。
