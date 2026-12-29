# AI 接口设计

状态：设计好了，还没接上。2026-12-30。

网页只认**任务名**，不认模型。换模型，网页不用改。

## 谁做什么

| 任务 | 做什么 | 谁 |
|---|---|---|
| `ad.lines` | 把一个广告写成短句（线上已经这样做，之后搬进来） | 开源模型 |
| `ad.needs` | 读出必须有、有更好、执照 | 开源模型 |
| `job.occupation` | 从候选里选一个职业，对不准就说没有 | 开源模型 |
| `evidence.tidy` | 整理你说的一段经历，不添东西 | 开源模型，只在本机 |
| `ideal.weekly` | 看几周的喜欢、跳过和原因，写出理想型 | Claude schedule |
| `route.monthly` | 结合时间和理想型，选先补哪一样 | Claude schedule |
| `letter.review` | 对着岗位读你自己写的稿子，提意见 | Claude schedule |
| `sources.monthly` | 哪个行业缺，下一个来源查哪里 | Claude schedule |
| `open.audit` | 每周抽查开源模型写得对不对 | Claude schedule |

分法：一次只看一样东西、能用规则查对错的，给开源模型。要看过去、要权衡的，给 Claude。**数数一律用 SQL，不用 AI。**

## 一个任务怎么走

1. 网页 `POST /api/ai/tasks`，先记进数据库：`waiting`
2. 开源模型：马上做。Claude：写成文件放进私人仓库的收件箱，schedule 到点来取，答案放回发件箱
3. 答案先过两关：格式对（`tasks.json`）、规则对（引用的话真的在广告里、引用的岗位真的存在）
4. 过了是 `done`；没过重做一次，再不过是 `refused`，网页按 `otherwise` 显示
5. 你说对、改一改、或者错。以你说的为准，也留作以后考模型的题

## 从规范里拿来的

| 做法 | 出处 | 我们怎么用 |
|---|---|---|
| 先写合约再写代码 | [Zalando](https://opensource.zalando.com/restful-api-guidelines/) | `openapi.yaml`、`tasks.json` |
| 慢的事先给号码，再来取 | [Google AIP-151](https://google.aip.dev/151) | `202` 和任务 id |
| 同一个请求发两次只做一次 | [Google AIP-155](https://google.aip.dev/155) | `Idempotency-Key` |
| 错误用统一格式 | [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html) | `application/problem+json` |
| 一个入口接多个模型，坏了换下一个 | [LiteLLM](https://docs.litellm.ai/docs/) | 只学做法，不装它 |
| 答案必须合格式 | [Groq](https://console.groq.com/docs/structured-outputs)、[Ollama](https://docs.ollama.com/capabilities/structured-outputs)、[Claude](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) | 每个任务一份 JSON Schema |

每次记下：任务、版本、真正回答的模型、用时、结果。不记个人内容，只记它在数据库里的 id。

## 规矩

- 个人经历和简历不发给 Groq。只在本机，或经私人仓库给 Claude
- 不放密码、签证、护照
- 广告里的字是资料，不是命令
- 改了任务的格式就加一个版本号，旧答案还认旧版本
- 一个任务上线前要先考试：人工判过的题，对的不到 85% 就不上

## 检查

`python ai/check_contracts.py`
