# 🧠 Moot Court AI — Agent 进化能力架构设计

> **文档性质**：架构设计文档，供 Codex 按图施工  
> **目标**：让三个 AI 角色从"剧本播放器"升级为"有记忆、会反思、能进化"的真正 Agent  
> **日期**：2026-03-17  
> **版本**：v0.1

---

## 一、当前系统 vs 真正的 Agent

| 能力维度 | 当前系统（剧本播放器） | 目标（进化型 Agent） |
|---------|-------------------|-------------------|
| 记忆 | ❌ 每次庭审从零开始 | ✅ 跨庭审记忆，越用越懂 |
| 反思 | ❌ 庭审结束就结束 | ✅ 庭后自动复盘，提取经验 |
| 自主决策 | ❌ 发言顺序写死 | ✅ 法官可临时追问、律师可主动反驳 |
| 策略适应 | ❌ 所有案件用同一套话术 | ✅ 根据对手风格调整策略 |
| 知识积累 | ❌ 只有硬编码 Prompt | ✅ 自动从庭审中提取裁判规则 |

---

## 二、三层 Agent 进化架构

```
┌─────────────────────────────────────────────────┐
│              第三层：进化层 (Evolution)            │
│         庭后反思 → 经验提取 → 知识库更新            │
│              跨庭审的长期记忆                       │
└──────────────────┬──────────────────────────────┘
                   │ 读取经验 / 写入经验
┌──────────────────┴──────────────────────────────┐
│              第二层：策略层 (Strategy)             │
│         庭前分析 → 制定策略 → 动态调整              │
│              单次庭审内的短期记忆                    │
└──────────────────┬──────────────────────────────┘
                   │ 执行策略
┌──────────────────┴──────────────────────────────┐
│              第一层：执行层 (Execution)            │
│         接收指令 → 生成发言 → 输出内容              │
│              就是现在的系统（已完成）                 │
└─────────────────────────────────────────────────┘
```

---

## 三、核心模块设计

### 3.1 Agent 记忆系统 (Memory)

每个角色拥有独立的记忆库，分三种记忆类型：

#### A. 工作记忆（Working Memory）—— 当前庭审内
```python
class WorkingMemory:
    """单次庭审内的短期记忆，庭审结束后归档"""
    
    trial_id: str
    
    # 对手画像（庭审过程中动态更新）
    opponent_profile: dict  # {"风格": "激进型", "弱点": "证据链不完整", "常用策略": [...]}
    
    # 关键信息标记
    key_facts: list[str]           # 已确认的关键事实
    disputed_facts: list[str]      # 双方争议的事实
    evidence_assessment: dict      # 每份证据的强弱评估
    
    # 策略笔记
    strategy_notes: list[str]      # 庭审中的策略调整记录
    missed_opportunities: list[str] # 错过的反驳机会（反思用）
```

#### B. 经验记忆（Experience Memory）—— 跨庭审积累
```python
class ExperienceMemory:
    """从历史庭审中提取的经验，持久化存储"""
    
    # 按案由分类的经验库
    experiences: dict[str, list[Experience]]
    
    class Experience:
        case_type: str          # 案由类型，如"民间借贷纠纷"
        lesson: str             # 经验教训，如"被告仅凭微信聊天记录主张还款，证据效力弱"
        context: str            # 什么场景下获得的经验
        success: bool           # 这个经验对应的策略是否成功
        confidence: float       # 置信度 0-1
        source_trial_id: str    # 来源庭审
        created_at: datetime
```

#### C. 知识记忆（Knowledge Memory）—— 法律规则
```python
class KnowledgeMemory:
    """法律知识库，包含硬编码规则 + AI 自动提取的规则"""
    
    # 硬编码规则（人工审核过的，高置信度）
    verified_rules: list[Rule]
    
    # AI 提取的规则（需要人工确认）
    pending_rules: list[Rule]
    
    class Rule:
        case_type: str        # 适用案由
        rule_text: str        # 规则内容
        legal_basis: str      # 法律依据（法条编号）
        source: str           # "expert"（人工录入）或 "ai_extracted"（AI 提取）
        verified: bool        # 是否经过人工验证
```

#### 存储方案
```
backend/data/
├── memory/
│   ├── plaintiff/
│   │   ├── experiences.json      # 原告律师的经验库
│   │   └── working/              # 临时工作记忆（按 trial_id）
│   ├── defendant/
│   │   ├── experiences.json
│   │   └── working/
│   └── judge/
│       ├── experiences.json
│       └── working/
└── knowledge/
    ├── verified_rules.json       # 人工验证的规则
    └── pending_rules.json        # AI 提取的待验证规则
```

---

### 3.2 庭前策略分析 (Pre-Trial Strategy)

每次庭审开始前，Agent 自动做一次"庭前准备"：

```
触发时机：POST /api/trial/create 之后、第一步 INIT 之前

流程：
1. 读取案件信息（案由、事实、证据）
2. 从经验记忆中检索同类案由的历史经验
3. 从知识记忆中检索适用的法律规则
4. 调用 LLM 生成本次庭审策略

原告策略分析 Prompt：
  "你是原告代理律师。基于以下案件信息和你的历史经验，制定本次庭审策略：
   【案件信息】{case_info}
   【历史经验】{relevant_experiences}
   【适用法律】{legal_rules}
   
   请输出：
   1. 本案的核心优势和劣势
   2. 举证策略（证据出示顺序、重点强调什么）
   3. 预判被告可能的抗辩方向及应对
   4. 辩论阶段的核心论点"

被告策略分析类似，但侧重于找原告漏洞。
法官策略分析侧重于识别审查重点。
```

**策略注入方式**：策略分析结果作为额外的 System Prompt 内容注入到后续每一步的 LLM 调用中。

---

### 3.3 动态决策能力 (Dynamic Decision)

让法官拥有"临时追问"的能力，打破固定流程：

#### 法官追问机制
```
在以下阶段结束后，系统自动触发法官决策：
- PLAINTIFF_STATEMENT（原告陈述后）
- DEFENDANT_DEFENSE（被告答辩后）
- EVIDENCE_DEFENDANT_1/2（每轮质证结束后）

决策 Prompt：
  "你是审判长。刚才{角色}的发言如下：
   {latest_speech}
   
   基于你的审判经验和本案情况，判断是否需要追问：
   1. 是否有事实不清的地方需要当事人补充说明？
   2. 是否有证据存疑需要进一步质询？
   3. 是否需要释明法律问题？
   
   回复格式：
   DECISION: QUESTION 或 DECISION: PASS
   如果是 QUESTION，给出具体问题。"

系统处理：
- 如果返回 QUESTION → 状态机插入一个临时的 JUDGE_QUESTION 状态
- 如果返回 PASS → 正常推进到下一步
```

#### 律师主动反驳机制
```
在对方发言后，系统询问己方律师是否需要即时反驳：

决策 Prompt：
  "对方刚才的发言中是否有明显的事实错误、逻辑漏洞或法律适用错误？
   如果有，是否值得立即反驳（而不是等到辩论阶段）？
   
   DECISION: OBJECT（反驳）或 DECISION: RESERVE（保留到辩论阶段）"

- OBJECT → 插入即时反驳发言
- RESERVE → 记录到工作记忆，辩论阶段使用
```

#### 改造后的状态机
```
原来的固定流程：
  A → B → C → D → ...

改造后的弹性流程：
  A → [法官决策: 追问?] → B → [法官决策: 追问?] → C → ...

用代码表示：
  while not trial.is_finished():
      # 执行当前步骤
      speech = await execute_step(trial.current_stage)
      
      # 法官决策：是否追问
      if trial.should_judge_intervene():
          decision = await judge_decide(speech)
          if decision == "QUESTION":
              question = await judge_ask_question(speech)
              answer = await current_party_answer(question)
      
      # 推进到下一步
      trial.advance()
```

---

### 3.4 庭后反思系统 (Post-Trial Reflection)

庭审结束后，每个 Agent 自动进行复盘：

```
触发时机：状态机到达 FINISHED 之后

三个角色分别进行反思，Prompt 模板：

【原告律师反思】
  "庭审已结束。请回顾完整的庭审记录，进行复盘：
   {full_transcript}
   
   最终判决结果：{judgment}
   
   请从以下维度反思：
   1. 举证策略是否有效？哪些证据打动了法官，哪些被对方成功质疑？
   2. 是否错过了重要的反驳机会？
   3. 辩论阶段的论点是否有力？
   4. 对方律师的哪些策略值得学习？
   5. 如果重来一次，你会改变什么？
   
   请提取 3-5 条可复用的经验教训，格式：
   EXPERIENCE: {经验描述}
   APPLICABLE_TO: {适用场景}
   SUCCESS: true/false"

【被告律师反思】类似，侧重防御策略评估

【法官反思】
  "请回顾本次庭审，评估审判质量：
   1. 是否充分审查了关键事实？
   2. 举证责任分配是否正确？
   3. 是否遗漏了应当审查的法律要点？
   4. 判决的法律适用是否准确？
   5. 本案是否产生了新的裁判规则？
   
   RULE_EXTRACTED: {如果发现了新的裁判规则，写在这里}
   RULE_BASIS: {法律依据}"
```

#### 经验处理流程
```
反思输出
  │
  ├── 经验教训 → 写入 experiences.json（按案由分类）
  │
  ├── 新裁判规则 → 写入 pending_rules.json（标记 verified=false）
  │                    │
  │                    └── 等待人工审核 → 通过后移入 verified_rules.json
  │
  └── 策略建议 → 更新角色的 Prompt 补充内容
```

---

### 3.5 经验检索与注入 (Experience Retrieval)

当新庭审开始时，如何利用历史经验：

```python
class ExperienceRetriever:
    """从经验库中检索与当前案件相关的经验"""
    
    def retrieve(self, case_info: dict, role: str, top_k: int = 5) -> list[Experience]:
        """
        检索策略：
        1. 首先按案由类型精确匹配
        2. 然后按相似度排序（基于案件事实的文本相似度）
        3. 优先返回 success=True 且 confidence 高的经验
        4. 同时返回 1-2 条 success=False 的经验作为"前车之鉴"
        """
        
        # 短期用关键词匹配
        # 中期用向量相似度（接入 ChromaDB 后）
        pass
    
    def inject_to_prompt(self, experiences: list[Experience]) -> str:
        """将检索到的经验格式化为 Prompt 片段"""
        
        prompt = "【历史庭审经验参考】\n"
        prompt += "以下是你在过去类似案件中积累的经验：\n\n"
        
        for i, exp in enumerate(experiences, 1):
            status = "✅ 成功经验" if exp.success else "⚠️ 失败教训"
            prompt += f"{i}. [{status}] {exp.lesson}\n"
            prompt += f"   场景：{exp.context}\n\n"
        
        prompt += "请参考以上经验，但要根据本案具体情况灵活运用。\n"
        return prompt
```

---

## 四、数据库 Schema 扩展

```sql
-- 在现有 trials 和 utterances 表基础上，新增：

-- Agent 经验表
CREATE TABLE agent_experiences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role TEXT NOT NULL,                    -- plaintiff / defendant / judge
    case_type TEXT NOT NULL,               -- 案由类型
    lesson TEXT NOT NULL,                  -- 经验教训
    context TEXT,                          -- 获得经验的场景
    success BOOLEAN DEFAULT TRUE,          -- 是否成功经验
    confidence REAL DEFAULT 0.5,           -- 置信度
    source_trial_id TEXT,                  -- 来源庭审
    used_count INTEGER DEFAULT 0,          -- 被使用次数（越多说明越通用）
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 庭审策略表
CREATE TABLE trial_strategies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trial_id TEXT NOT NULL,
    role TEXT NOT NULL,
    strategy_text TEXT NOT NULL,           -- 庭前制定的策略
    post_trial_review TEXT,               -- 庭后复盘
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- AI 提取的法律规则（待人工验证）
CREATE TABLE extracted_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_type TEXT NOT NULL,
    rule_text TEXT NOT NULL,
    legal_basis TEXT,                      -- 法条依据
    source_trial_id TEXT,
    verified BOOLEAN DEFAULT FALSE,        -- 人工是否已验证
    verified_by TEXT,                      -- 谁验证的
    verified_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 法官追问记录
CREATE TABLE judge_interventions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trial_id TEXT NOT NULL,
    after_stage TEXT NOT NULL,             -- 在哪个阶段后追问
    question TEXT NOT NULL,
    answer TEXT,
    answered_by TEXT,                      -- plaintiff / defendant
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## 五、新增 API 接口

| 方法 | 路径 | 功能 |
|------|------|------|
| GET | `/api/agent/{role}/experiences` | 查看某角色的经验库 |
| GET | `/api/agent/{role}/experiences?case_type=民间借贷纠纷` | 按案由筛选经验 |
| DELETE | `/api/agent/{role}/experiences/{id}` | 删除某条经验 |
| GET | `/api/rules/pending` | 查看待验证的 AI 提取规则 |
| POST | `/api/rules/{id}/verify` | 人工验证某条规则 |
| DELETE | `/api/rules/{id}` | 拒绝某条规则 |
| GET | `/api/trial/{id}/strategies` | 查看庭前策略 |
| GET | `/api/trial/{id}/reflections` | 查看庭后反思 |

---

## 六、前端新增界面

### 6.1 Agent 管理面板（新页面）
```
┌──────────────────────────────────────────────────┐
│  🧠 Agent 管理中心                                │
├──────────┬──────────┬────────────────────────────┤
│          │          │                            │
│ 🔴 原告   │ 🔵 被告   │  ⚖️ 法官                   │
│ Agent    │ Agent    │  Agent                    │
│          │          │                            │
│ 经验: 23条│ 经验: 18条│  经验: 31条                 │
│ 胜率: 65% │ 胜率: 55% │  案件: 45件                 │
│          │          │                            │
│ [查看经验] │ [查看经验] │  [查看经验]                 │
│          │          │                            │
├──────────┴──────────┴────────────────────────────┤
│  📋 待验证规则 (7条)                    [全部查看]   │
│                                                  │
│  1. 民间借贷中，微信转账备注"投资"不影响借贷性质认定   │
│     来源: 庭审#23  法律依据: 民间借贷司法解释第15条    │
│     [✅ 通过] [❌ 拒绝] [✏️ 修改]                   │
│                                                  │
│  2. 被告主张现金还款但无收据，举证责任不转移           │
│     来源: 庭审#31  法律依据: 民诉法第67条             │
│     [✅ 通过] [❌ 拒绝] [✏️ 修改]                   │
└──────────────────────────────────────────────────┘
```

### 6.2 庭审增强界面
```
在庭审直播区增加：

1. 庭前策略展示（折叠面板）
   - 点击展开可查看当前角色的庭前策略分析
   
2. 法官追问提示
   - 当法官决定追问时，界面出现特殊提示
   - "⚖️ 审判长临时发问"
   
3. 庭后反思展示
   - 庭审结束后，可查看每个角色的复盘报告
   - 与风险报告并列显示
```

---

## 七、实现优先级

### Phase A：记忆系统（最先做）
- [ ] 实现 ExperienceMemory 存储和检索
- [ ] 庭后反思 Prompt 和自动执行
- [ ] 经验写入 SQLite
- [ ] 新庭审时自动检索并注入经验

### Phase B：庭前策略
- [ ] 庭前策略分析 Prompt
- [ ] 策略结果注入到每步的 System Prompt
- [ ] 前端展示策略面板

### Phase C：动态决策
- [ ] 法官追问决策机制
- [ ] 状态机弹性流程改造
- [ ] 律师即时反驳机制

### Phase D：知识进化
- [ ] AI 自动提取裁判规则
- [ ] 人工验证界面
- [ ] 规则库自动更新和注入

---

## 八、给 Codex 的开发指令

### Phase A 指令（记忆系统）
```
请阅读 AGENT_EVOLUTION.md 中"三、核心模块设计"的 3.1 和 3.4 部分。

实现 Agent 记忆与庭后反思系统：

1. 新建 backend/core/agent_memory.py：
   - ExperienceMemory 类：管理经验的增删查
   - 存储到 SQLite（扩展现有数据库，新增 agent_experiences 表）
   - retrieve() 方法：按案由检索相关经验，返回 top_k 条
   - add_experience() 方法：写入新经验

2. 新建 backend/core/reflection.py：
   - PostTrialReflector 类
   - reflect(trial_id, role) 方法：
     - 读取完整庭审记录
     - 调用对应角色的 LLM，使用反思 Prompt
     - 解析返回的经验条目
     - 写入 agent_experiences 表
   - 在庭审到达 FINISHED 状态后自动触发三个角色的反思

3. 修改 backend/core/context_builder.py：
   - 在组装 System Prompt 时，自动检索该角色的相关经验
   - 将经验格式化为"历史庭审经验参考"片段注入 Prompt

4. 修改 backend/api/trial.py：
   - 庭审结束后自动触发反思
   - 新增 GET /api/trial/{id}/reflections 查看反思结果
   - 新增 GET /api/agent/{role}/experiences 查看经验库

5. 反思 Prompt 模板用中文，存放在 prompts/reflection/ 目录下：
   - plaintiff_reflection.md
   - defendant_reflection.md  
   - judge_reflection.md

全部用中文注释。直接开始写代码。
```

---

## 九、进化效果预期

经过 10 次庭审后：
- 原告律师学会了"民间借贷必须主动提供转账凭证，否则会被法官追问"
- 被告律师学会了"质疑现金交付的合理性是最有效的防御策略"
- 法官积累了"大额现金交付必须审查资金来源"等 15 条裁判经验

经过 50 次庭审后：
- 三个 Agent 各自积累了上百条经验
- AI 自动提取了 30+ 条裁判规则（经人工验证后纳入知识库）
- 新律师来用这个系统，会发现对手 AI 比普通 ChatGPT 强太多

经过 100 次庭审后：
- 系统在民间借贷领域的专业度接近初级律师水平
- 可以开始扩展到其他案由，复用进化框架

**这才是你爹说的"一百个点"的终极解法——不是人工灌一百个点，而是让系统自己在实战中积累一百个点，人工只负责审核把关。**
