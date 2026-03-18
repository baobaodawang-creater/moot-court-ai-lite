# 🏛️ Moot Court AI — 独立轻量版架构蓝图

> **文档性质**：技术架构设计文档，供 Codex / Claude Code 按图施工  
> **作者**：Claude (Opus) × Gemini 联合设计，Neo 审定  
> **日期**：2026-03-17  
> **版本**：v0.1 MVP

---

## 一、项目定位与核心理念

### 1.1 我们在做什么

一个**纯本地运行**的 AI 模拟法庭 Web 应用。用户在 Mac 上启动服务，浏览器打开即用。三个 AI 角色（原告律师、被告律师、法官）按照中国民事诉讼庭审流程严格轮流发言，用户通过「下一步」按钮推进庭审。

### 1.2 为什么不用 OpenClaw / AutoGen / CrewAI

我们之前在 OpenClaw 上踩过的坑：

| 痛点 | 根因 |
|------|------|
| auth-profiles.json 鉴权地狱 | 通用框架为"开放式任务"设计的过度抽象 |
| 子工作流 session 挂起 | 书记员 AI 自主调度导致的不确定性 |
| Docker 数据卷权限、端口冲突 | 重型容器化部署对轻量场景是杀鸡用牛刀 |
| Token 浪费在"思考该叫谁说话" | 通用路由机制 vs 我们固定的回合制 |

### 1.3 核心设计哲学

**"代码控制流程，大模型只管生成台词。"**

- **开除书记员 AI**：后端 Python 状态机就是绝对可靠的书记员
- **三个纯粹的打工人**：原告、被告、法官只在代码调用时开口
- **零框架依赖**：不引入任何多 Agent 框架库，纯手写核心逻辑

### 1.4 参考项目（仅供思路借鉴，不直接依赖）

- **AgentCourt**（深圳先进院）：中国民事庭审模拟，含对抗进化机制
- **SimCourt**：最新的中国刑事庭审模拟框架，5 阶段 5 角色
- **Ollama Debater**：本地 LLM 双 Agent 辩论，Gradio UI，流式输出
- **我们自己的 OpenClaw moot-court-ai 仓库**：已有的 SOUL.md 角色设定可复用

---

## 二、技术栈选型

### 2.1 总览

```
┌─────────────────────────────────────────────┐
│                  浏览器 (前端)                 │
│         React + TailwindCSS + shadcn/ui      │
│              SSE 流式接收                      │
└──────────────────┬──────────────────────────┘
                   │ HTTP / SSE
┌──────────────────┴──────────────────────────┐
│                 后端 (FastAPI)                │
│  ┌────────────┐ ┌──────────┐ ┌───────────┐  │
│  │ 状态机 FSM │ │ LLM 调度 │ │ 上下文构建 │  │
│  └────────────┘ └──────────┘ └───────────┘  │
│              SQLite (庭审记录)                 │
└──────────────────────────────────────────────┘
                   │ OpenAI 兼容 API
    ┌──────────────┼──────────────┐
    ▼              ▼              ▼
DeepSeek API   阿里云百炼      LM Studio
(deepseek-chat) (qwen-max)   (本地模型)
```

### 2.2 具体选型与理由

| 层级 | 选型 | 理由 |
|------|------|------|
| **后端** | Python 3.12 + FastAPI | 对接各大模型 SDK 最丝滑；原生异步 + SSE |
| **前端** | React 18 + Vite + TailwindCSS | Claude/Codex 极擅长；Vite 零配置热更新 |
| **UI 组件** | shadcn/ui | 专业感开箱即用，可深度定制 |
| **数据存储** | SQLite（庭审记录）+ 本地 Markdown 文件（案件/证据） | 零部署成本，即插即用 |
| **LLM 调用** | `openai` Python SDK（统一兼容层） | 一套代码对接 DeepSeek / Qwen / LM Studio |
| **流式输出** | Server-Sent Events (SSE) | 比 WebSocket 简单，单向推送足够 |

### 2.3 LLM 模型分配策略

| 角色 | 默认模型 | API Base URL | 备注 |
|------|---------|-------------|------|
| 原告律师 🔴 | `deepseek-chat` | `https://api.deepseek.com/v1` | 进攻型，逻辑严密 |
| 被告律师 🔵 | `qwen-max` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | 防御型，寻找漏洞 |
| 法官 ⚖️ | LM Studio 本地模型 | `http://localhost:1234/v1` | 中立裁判，本地零成本 |

> **可配置**：所有角色的模型/API 均可在 `.env` 或前端设置面板中切换。
> 不同模型产生的"立场差异"反而能增强对抗感——这是多模型的天然优势。

---

## 三、核心模块设计

### 3.1 法庭状态机 (Trial FSM)

这是整个系统的心脏。**绝对确定性、绝不跑偏。**

```
状态流转图：

INIT (开庭宣告)
  │
  ▼
PLAINTIFF_STATEMENT (原告陈述诉讼请求与事实)
  │
  ▼
DEFENDANT_DEFENSE (被告答辩)
  │
  ▼
EVIDENCE_PLAINTIFF_1 (原告举证第1轮)
  │
  ▼
EVIDENCE_DEFENDANT_1 (被告质证第1轮)
  │
  ▼
EVIDENCE_PLAINTIFF_2 (原告举证第2轮)  ← 可配置轮数
  │
  ▼
EVIDENCE_DEFENDANT_2 (被告质证第2轮)
  │
  ▼
JUDGE_FOCUS (法官归纳争议焦点)
  │
  ▼
DEBATE_PLAINTIFF (原告辩论)
  │
  ▼
DEBATE_DEFENDANT (被告辩论)
  │
  ▼
FINAL_STATEMENT_PLAINTIFF (原告最后陈述)
  │
  ▼
FINAL_STATEMENT_DEFENDANT (被告最后陈述)
  │
  ▼
JUDGMENT (法官宣判)
  │
  ▼
FINISHED (庭审结束)
```

**关键设计点：**

- 每个状态绑定一个「角色」和一个「System Prompt 模板」
- 状态机只能**单向前进**，不能回退（符合真实庭审）
- 举证质证轮数可配置（默认 2 轮）
- 每次 `next_step()` 调用：读取当前状态 → 确定角色 → 组装 Prompt → 调用 LLM → 记录发言 → 推进到下一状态

### 3.2 上下文构建器 (Context Builder)

**核心原则：精准投喂，按需注入。**

不是把所有信息一股脑塞给 AI，而是根据当前阶段，只注入该知道的内容：

| 阶段 | System Prompt 包含 | 历史上下文包含 |
|------|-------------------|--------------|
| 原告陈述 | 角色设定 + 案件事实（原告视角）+ 原告证据清单 | 无（第一个发言） |
| 被告答辩 | 角色设定 + 案件事实（被告视角）+ 被告证据清单 | 原告的陈述 |
| 举证质证 | 角色设定 + **当前轮次要质证的证据原文** | 之前所有发言 |
| 法官归纳 | 角色设定 + 法律条文参考 | 全部举证质证记录 |
| 辩论 | 角色设定 + 争议焦点（法官归纳的） | 全部历史 |
| 宣判 | 角色设定 + 适用法律 + 判决模板 | 全部历史 |

**Token 优化策略：**
- 历史记录超过阈值时，对早期发言做**摘要压缩**
- 证据原文只在举证阶段注入，其他阶段用证据编号引用

### 3.3 LLM 调度器 (LLM Engine)

```python
# 伪代码示意
async def call_llm(role: str, system_prompt: str, messages: list) -> AsyncGenerator:
    config = get_role_config(role)  # 从 .env 读取 api_key, base_url, model
    client = AsyncOpenAI(api_key=config.api_key, base_url=config.base_url)
    stream = await client.chat.completions.create(
        model=config.model,
        messages=[{"role": "system", "content": system_prompt}] + messages,
        stream=True,
        temperature=config.temperature,  # 原告0.7偏激进，法官0.3偏稳重
    )
    async for chunk in stream:
        yield chunk.choices[0].delta.content or ""
```

**统一用 `openai` SDK**，通过 `base_url` 切换供应商，零适配成本。

---

## 四、前端 UI 设计

### 4.1 整体布局：三栏式法庭工作台

```
┌──────────────────────────────────────────────────────────────┐
│  ⚖️ AI 模拟法庭 · 民事庭审系统                    [设置] [导出]  │
├──────────────┬───────────────────────────┬───────────────────┤
│              │                           │                   │
│   📁 卷宗区   │     🏛️ 庭审直播区          │   📊 信息面板      │
│              │                           │                   │
│  [案件概况]   │  ┌─────────────────────┐  │  当前阶段:         │
│  [原告证据]   │  │ ⚖️ 法官：            │  │  [举证质证 2/4]    │
│  [被告证据]   │  │ 现在进入举证质证阶段  │  │                   │
│  [法律条文]   │  │ 请原告出示证据...    │  │  发言统计:         │
│              │  └─────────────────────┘  │  🔴 原告: 3次      │
│  ────────    │  ┌─────────────────────┐  │  🔵 被告: 2次      │
│  证据1:       │  │ 🔴 原告律师：       │  │  ⚖️ 法官: 1次     │
│  借款合同     │  │ 根据证据一所示...    │  │                   │
│  (全文预览)   │  │ █ (打字机效果)      │  │  Token 消耗:       │
│              │  └─────────────────────┘  │  总计: 12,450      │
│              │                           │                   │
├──────────────┴───────────────────────────┴───────────────────┤
│  ▰▰▰▰▰▰▱▱▱▱▱▱  举证质证 (第2轮/共4轮)                         │
│                                                              │
│  [⏮ 重来]  [▶ 下一步：被告质证]  [⏸ 暂停/人工接管]  [📥 导出记录] │
└──────────────────────────────────────────────────────────────┘
```

### 4.2 核心交互

1. **下一步按钮**：用户每次点击，后端推进一步，SSE 流式返回 AI 发言
2. **人工接管模式**：暂停 AI，用户手动输入一段律师陈述，再恢复 AI
3. **证据联动**：当 AI 提到"证据一"时，左侧卷宗区自动高亮对应证据
4. **导出**：一键导出完整庭审记录为 Markdown / PDF

### 4.3 视觉风格

- **色调**：深色底 + 暖色点缀，模拟正式法庭的庄重感
- **角色区分**：🔴 红队原告（暖红色标签）、🔵 蓝队被告（冷蓝色标签）、⚖️ 法官（金色标签）
- **动效**：打字机效果（逐字流式）、阶段切换时的过渡动画、发言气泡的入场动画

---

## 五、数据结构设计

### 5.1 案件配置文件 (Markdown)

```
cases/
├── 民间借贷纠纷案/
│   ├── case_info.md          # 案件基本信息
│   ├── plaintiff_facts.md    # 原告主张的事实
│   ├── defendant_facts.md    # 被告主张的事实
│   ├── evidence/
│   │   ├── plaintiff/
│   │   │   ├── P01_借款合同.md
│   │   │   └── P02_转账记录.md
│   │   └── defendant/
│   │       ├── D01_还款凭证.md
│   │       └── D02_聊天记录.md
│   └── legal_references.md   # 相关法条
```

### 5.2 角色 System Prompt 模板

```
prompts/
├── plaintiff.md    # 原告律师角色设定
├── defendant.md    # 被告律师角色设定
├── judge.md        # 法官角色设定
└── stage_instructions/
    ├── opening.md
    ├── statement.md
    ├── evidence.md
    ├── debate.md
    └── judgment.md
```

每个 System Prompt = `角色基础设定` + `当前阶段指令` + `动态注入的案件/证据内容`

### 5.3 SQLite 数据库

```sql
-- 庭审会话
CREATE TABLE trials (
    id TEXT PRIMARY KEY,
    case_name TEXT,
    status TEXT,  -- FSM 当前状态
    config JSON,  -- 模型配置、轮数等
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

-- 发言记录（完整 transcript）
CREATE TABLE utterances (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trial_id TEXT REFERENCES trials(id),
    stage TEXT,       -- FSM 状态名
    role TEXT,        -- plaintiff / defendant / judge / human
    content TEXT,     -- 发言全文
    token_count INTEGER,
    created_at TIMESTAMP
);
```

---

## 六、后端目录结构

```
moot-court-lite/
├── backend/
│   ├── main.py                 # FastAPI 入口
│   ├── requirements.txt
│   ├── .env.example            # 环境变量模板
│   ├── core/
│   │   ├── __init__.py
│   │   ├── state_machine.py    # 庭审状态机 FSM
│   │   ├── llm_client.py       # 统一 LLM 调用层
│   │   ├── context_builder.py  # 上下文组装器
│   │   └── transcript.py       # 庭审记录管理（SQLite）
│   ├── prompts/                # 角色 & 阶段 Prompt 模板
│   │   ├── plaintiff.md
│   │   ├── defendant.md
│   │   ├── judge.md
│   │   └── stages/
│   ├── cases/                  # 案件数据（Markdown）
│   │   └── sample_case/
│   └── api/
│       ├── __init__.py
│       ├── trial.py            # /api/trial/* 路由
│       └── config.py           # /api/config/* 路由
├── frontend/
│   ├── package.json
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/
│   │   │   ├── CourtRoom.jsx       # 庭审直播主区
│   │   │   ├── CasePanel.jsx       # 左侧卷宗区
│   │   │   ├── InfoPanel.jsx       # 右侧信息面板
│   │   │   ├── ControlBar.jsx      # 底部控制台
│   │   │   └── SpeechBubble.jsx    # 发言气泡组件
│   │   ├── hooks/
│   │   │   └── useSSE.js           # SSE 流式接收 Hook
│   │   └── styles/
│   └── vite.config.js
├── README.md
└── start.sh                    # 一键启动脚本
```

---

## 七、API 接口设计

### 7.1 核心接口

| 方法 | 路径 | 功能 | 返回 |
|------|------|------|------|
| POST | `/api/trial/create` | 创建新庭审（选择案件） | `{ trial_id, status }` |
| GET | `/api/trial/{id}/next` | 推进下一步（SSE 流式） | `text/event-stream` |
| POST | `/api/trial/{id}/human_input` | 人工接管输入 | `{ ok }` |
| GET | `/api/trial/{id}/transcript` | 获取完整庭审记录 | `[utterances]` |
| GET | `/api/trial/{id}/status` | 获取当前状态 | `{ stage, role, progress }` |
| GET | `/api/cases` | 列出可用案件 | `[case_names]` |
| GET | `/api/config` | 获取/修改模型配置 | `{ roles_config }` |

### 7.2 SSE 事件格式

```
event: stage_info
data: {"stage": "EVIDENCE_PLAINTIFF_1", "role": "plaintiff", "label": "原告举证（第1轮）"}

event: token
data: {"content": "根据"}

event: token
data: {"content": "证据一"}

event: done
data: {"token_count": 342, "next_stage": "EVIDENCE_DEFENDANT_1", "next_role": "defendant"}
```

---

## 八、开发路线图

### Phase 1: 后端 MVP（最先做）

- [ ] 状态机 FSM 实现
- [ ] LLM 调度器（`openai` SDK 统一封装）
- [ ] 上下文构建器
- [ ] `/api/trial/next` SSE 接口
- [ ] 内置一个示例案件（民间借贷纠纷）

**验证标准**：用 `curl` 或 Postman 连续调用 `/next`，能看到三个角色按流程轮流输出流式文本。

### Phase 2: 前端工作台

- [ ] 三栏布局 + 响应式
- [ ] SSE 流式接收 + 打字机效果
- [ ] 卷宗区选项卡切换
- [ ] 阶段进度条
- [ ] 角色颜色区分

### Phase 3: 增强功能

- [ ] 人工接管模式（暂停 AI，人工输入）
- [ ] 庭审记录导出（Markdown / PDF）
- [ ] 多案件管理
- [ ] 自定义 Prompt 编辑器
- [ ] 证据联动高亮

### Phase 4: 打磨（可选）

- [ ] 本地 PDF 解析（拖入起诉状自动提取信息）
- [ ] 庭审回放功能
- [ ] 评分系统（法官对双方论点打分）
- [ ] 打包为 macOS 应用（Electron / Tauri）

---

## 九、与 Gemini 方案的差异点

| 方面 | Gemini 原方案 | Claude 调整后 |
|------|-------------|-------------|
| 法官模型 | DeepSeek | **LM Studio 本地模型**（零成本 + 中立性更强） |
| 前端框架 | Next.js | **Vite + React**（本地应用不需要 SSR，更轻） |
| 状态粒度 | 7 个状态 | **14 个状态**（区分举证/质证、辩论双方、最后陈述） |
| 证据注入 | 未细化 | **分阶段精准注入**（Token 优化策略） |
| 人工接管 | 提到但未设计 | **设计了完整的接口和交互流** |
| 数据存储 | SQLite | SQLite + **Markdown 文件系统**（案件数据可读可编辑） |

---

## 十、给 Codex 的开发指令

> 以下内容可以直接粘贴到 ChatGPT Codex 的仓库中作为 `ARCHITECTURE.md`，
> 然后在 Codex 中发指令："请阅读 ARCHITECTURE.md，按 Phase 1 开始实现后端 MVP。"

### Codex 执行清单（Phase 1）

```
1. 阅读本文档的"六、后端目录结构"，创建完整的目录骨架
2. 实现 core/state_machine.py：
   - 定义 TrialStage 枚举（14个状态）
   - 实现 TrialFSM 类，包含 current_stage, advance(), get_current_role() 等方法
   - 举证质证轮数可通过构造参数配置
3. 实现 core/llm_client.py：
   - 使用 openai AsyncOpenAI 封装
   - 支持传入 base_url, api_key, model
   - 返回 AsyncGenerator[str, None] 流式输出
4. 实现 core/context_builder.py：
   - 根据当前 stage 读取对应的 Prompt 模板
   - 从案件文件夹加载案件信息和证据
   - 按照"四、3.2 上下文构建器"的规则组装 messages
5. 实现 main.py + api/trial.py：
   - POST /api/trial/create
   - GET /api/trial/{id}/next (SSE)
   - GET /api/trial/{id}/status
6. 创建 .env.example：
   DEEPSEEK_API_KEY=sk-xxx
   QWEN_API_KEY=sk-xxx
   LM_STUDIO_BASE_URL=http://localhost:1234/v1
7. 创建 cases/sample_case/ 示例案件（民间借贷纠纷）
8. 创建 prompts/ 下的角色和阶段 Prompt 模板（用中文）

技术约束：
- Python 3.12+, FastAPI, openai SDK, aiosqlite
- 不引入任何多 Agent 框架
- 所有中文内容，包括 Prompt、注释、日志
- requirements.txt 精简，只放必需依赖
```

---

## 附录：一键启动脚本

```bash
#!/bin/bash
# start.sh - 一键启动 Moot Court AI

echo "🏛️ 启动 AI 模拟法庭..."

# 检查 .env
if [ ! -f backend/.env ]; then
    echo "⚠️  请先复制 backend/.env.example 为 backend/.env 并填入 API Key"
    exit 1
fi

# 启动后端
cd backend
pip install -r requirements.txt -q
uvicorn main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
echo "✅ 后端已启动 (PID: $BACKEND_PID)"

# 启动前端
cd ../frontend
npm install -q
npm run dev &
FRONTEND_PID=$!
echo "✅ 前端已启动"

echo ""
echo "🌐 打开浏览器访问: http://localhost:5173"
echo "📡 后端 API: http://localhost:8000/docs"
echo ""
echo "按 Ctrl+C 停止所有服务"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT
wait
```
