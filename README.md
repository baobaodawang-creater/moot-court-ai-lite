# Moot Court AI Lite

一个本地运行的 AI 模拟法庭系统。三位 AI 角色进行红蓝对抗式庭审：
- 🔴 原告律师（进攻）
- 🔵 被告律师（防守）
- ⚖️ 法官（裁判）

用户通过“下一步”推进庭审流程，系统按民事诉讼阶段输出流式发言，并支持庭审记录导出。

## 一键启动

在项目根目录执行：

```bash
chmod +x start.sh stop.sh
./start.sh
```

启动成功后访问：
- 前端: [http://localhost:5173](http://localhost:5173)
- 后端接口文档: [http://localhost:8000/docs](http://localhost:8000/docs)

停止服务：

```bash
./stop.sh
```

## 首次使用说明

首次使用前必须先配置后端环境变量：

```bash
cp backend/.env.example backend/.env
# 然后编辑 backend/.env，填入你的 API Key
```

`start.sh` 会自动完成以下操作：
- 检查 `backend/.env` 是否存在
- 若 `backend/venv` 不存在则自动创建
- 安装后端依赖
- 若 `frontend/node_modules` 不存在则自动执行 `npm install`
- 后台启动前后端，并在 `Ctrl+C` 时一起停止

## 技术栈

- 后端：Python 3.12、FastAPI、OpenAI SDK、SQLite、ReportLab
- 前端：React 18、Vite、TailwindCSS、shadcn/ui 风格组件
- 通信：HTTP + SSE（流式输出）

## 目录结构

- `backend/`：后端服务、状态机、LLM 调度、SQLite、PDF 导出
- `frontend/`：庭审工作台 UI
- `start.sh`：一键启动脚本
- `stop.sh`：一键停止脚本
