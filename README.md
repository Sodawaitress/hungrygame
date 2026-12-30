# Hunger Game（心动公司）

每天自己更新的求职页：读公司公开的招聘数据，算出谁新开、谁关了，生成一个网页。

要做什么、做到哪：[PRODUCT.md](PRODUCT.md)。

- `fetch.py` 抓岗位。抓不到就留着上一份好的并标明；数量突然塌掉，先等第二天确认；关掉的当天撤下。
- `market.py` 抓 Stats NZ 的行业岗位数。
- `scout_export.py` 在私人仓库那边跑，从每日求职侦察里只取岗位、公司、城市、链接、截止日，写成 `data/scout.json`。
- `links.py` 每天复查这些链接还在不在，连续两天说关了才算关。不碰 SEEK 和 LinkedIn，页面上写明哪天看到的，21 天后撤下。
- `writer.py` 让开源模型给每个广告写短句（网上用 Groq 的 GPT-OSS 120B，下架了会自动换备用的；本机用 Ollama），每句都按规则核对：词和数字必须在广告里出现过，签证、国籍、薪水不让它写。只写新广告。
- `build.py` 生成 `site/index.html`。还没写到的岗位也会上，只列事实。
- `check.py` 网页有问题就不上线；`check.py --health` 有东西悄悄停更就报错，GitHub 会发邮件。
- `drill.py` 故意弄坏来试，不联网。
- `moves.py` 岗位的进出账本。`data/moves.jsonl` 只加不改，重放一遍必须正好等于现在开着的岗位，对不上当天就报错。
- `casual.py` Chips：摘果、包装、餐饮、酒店、建筑。要技能的也放，只做标记。读 PickNZ、seasonaljobs 的网站地图和 Accor 的公开接口，只读新的页面。
- `odd.py` Champignon：艺术驻地、委托创作、护林小屋志愿者。每天读 patronage.nz 的公开接口，手写的几条每天去官网看是否还开着。
- `local/` 本地版：同一个网页，喜欢、原因、投递都存进你电脑上的 PostgreSQL。`pip install -r local/requirements.txt`，`python local/app.py`，打开 http://localhost:8090 。测试：`python local/test_app.py`，`python local/test_forage.py`（找词、开场原话）。
- 让本地版一直开着（Mac）：`local/always_on.sh install`，开机自己启动，停了自己重开。`restart` 重开并更新，`off` 关掉，`log` 看记录。
- `ai/` AI 任务的接口设计，还没接上。
- `menu.py` 先猜每个岗位是 Chips / Chicken / Cake / Champignon，网页上自己贴的标签优先。
- `project.py` 项目指南（手写）。广告里有对应技能的岗位会显示。页面上的代码从 `projects/` 里跑过测试的程序直接截取。
- `projects/stock/` C# 库存小系统。`stock.yml` 每次改动在 SQLite 和 SQL Server 上各测一遍。
- `.github/workflows/watchdog.yml` 傍晚看线上的网页是不是今天的。不是就补跑一次，并报错发邮件；还在跑就不插手。
- `.github/workflows/daily.yml` 每天跑两次，第二次是补漏。

加一家公司：在 `companies.json` 写上它的招聘系统，再在 `content.py` 写介绍，或只在 `BARE` 里写名字和网站。

只存从广告里提取的事实、短句和链接，不存广告全文。线上要在仓库的 Secrets 里放 `GROQ_API_KEY`，和股票网页同名。不抓 SEEK。

不会自动更新的：公司介绍、移民局认证雇主名单和时薪门槛（移民局不让程序读），页面上写着查的日期。
