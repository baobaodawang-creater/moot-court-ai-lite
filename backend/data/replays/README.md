# Replay 数据说明

本目录用于存放“预录回放模式（mode=replay）”的演示数据，供后端在不调用大模型时，按既定庭审流程输出稳定、可复现的 SSE 流。

## 目录定位

- 路径：`backend/data/replays/`
- 选择理由：
  - 现有项目已将运行期数据集中在 `backend/data/`（如 `trials.db`、导出文件、上传文件）。
  - replay 属于“后端可读取的数据资产”，不属于 `backend/cases/` 的原始案卷结构。
  - 放在 `backend/data/` 下可与后续导入、导出、数据库等数据读写链路保持一致风格。

## 推荐 JSON 结构（面向 SSE 回放）

顶层字段建议：

- `demo_id`: 唯一 ID
- `title`: 标题
- `case_type`: 案由类型
- `summary`: 案件摘要
- `mode`: 固定为 `replay`
- `evidence_rounds`: 与 FSM 对齐（当前默认 2）
- `stage_order`: 阶段顺序（应与后端 FSM 一致）
- `stages`: 分阶段预录内容（回放主数据）
- `transcript`: 完整庭审记录（便于直接落库或校验）
- `risk_report`: 庭审结束后的风险推演报告
- `metadata`: 创建时间、适用说明、版本等

`stages` 中每个对象建议包含：

- `index`: 阶段序号
- `stage`: 阶段编码（如 `INIT`）
- `role`: 当前发言角色（judge/plaintiff/defendant）
- `label`: 阶段中文标题
- `full_text`: 该阶段完整输出
- `token_chunks`: 可逐段发送的分片（用于 SSE 的 `token` 事件）
- `done`: 回放结束信息，建议包含 `next_stage`、`next_role`

## 与现有 SSE 的映射

后端回放时可按以下顺序发事件：

1. `stage_info`：来自 `stages[i]` 的 `stage/role/label`
2. `token`：依次遍历 `token_chunks`
3. `done`：发送 `token_count` 与 `done.next_stage/next_role`

这与当前 `/api/trial/{trial_id}/next` 的事件协议保持一致，前端 `useSSE` 可直接复用。
