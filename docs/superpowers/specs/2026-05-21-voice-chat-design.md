# 语音对话助手 - 设计文档

**日期：** 2026-05-21
**状态：** 已确认

---

## 概述

将 Ollama 本地模型（llama2）集成到现有项目，实现语音输入 → 多轮对话 → 语音播读的整体功能。

---

## 架构设计

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  index.html │ ──▶ │  server.py  │ ──▶ │   Ollama    │
│  (前端)      │ ◀── │  (Flask)    │ ◀── │  llama2     │
└─────────────┘     └─────────────┘     └─────────────┘
   语音输入            API代理            本地模型
   显示+播读           CORS解决
```

---

## 前端改动 (index.html)

### 界面改造
- 新增消息显示区域（聊天记录）
- 用户消息右对齐，模型回复左对齐
- 保留语音按钮（现有 Web Speech API）
- 新增发送按钮，回车键触发发送

### 功能
- 语音输入 → 转文字（Web Speech API）
- 文字输入 → 发送后端
- 模型回复展示在聊天区域
- 模型回复使用 Web Speech Synthesis（TTS）播读

### 数据流
1. 用户点击麦克风，说语音
2. 语音转为文字，显示在输入框
3. 用户按回车或点击发送
4. 输入框清空，用户消息显示在聊天区
5. 请求后端 `/chat`
6. 模型回复显示在聊天区
7. TTS 播读回复内容

---

## 后端 (server.py)

### API 端点

**POST /chat**
- 请求：`{ "message": "用户输入文字", "history": [...] }`
- 响应：`{ "response": "模型回复", "history": [...] }`
- history 维持多轮对话上下文

### 对话历史
- 服务端维护 session 级别对话历史
- 可选：前端也维护一份 history 同步

### Ollama 调用
- 地址：`http://localhost:11434/api/chat`
- 模型：`llama2`
- 流式响应可选（非必须）

---

## 语音识别方案

**Web Speech API**（现有 index.html 实现）
- 浏览器原生，Chrome/Edge 支持
- 维护现有代码，不更换

**备用方案：** sound translation.py
- Whisper 语音识别
- 作为独立模块保留

---

## TTS 方案

**Web Speech Synthesis**（浏览器原生）
- `speechSynthesis.speak()` 播读模型回复
- 中文语音支持
- 无需额外依赖

---

## 文件变更

| 文件 | 变更 |
|------|------|
| index.html | 大改，新增聊天界面 |
| server.py | 新增，Flask API |
| sound translation.py | 优化整合（可选） |

---

## 实现顺序

1. **server.py** - 后端 API（隔离开发，先验证 Ollama 连接）
2. **index.html** - 前端界面（聊天+语音）
3. **sound translation.py** - 优化整合（如需要）

---

## 待确认细节

- [ ] Ollama CORS 是否需要配置
- [ ] TTS 是否需要暂停/停止控制
- [ ] 对话历史长度限制