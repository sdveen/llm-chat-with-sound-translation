# 语音对话助手 - 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现语音输入 → Ollama多轮对话 → 语音播读的完整功能

**Architecture:** Flask后端代理Ollama API，前端index.html实现对话界面和语音输入输出

**Tech Stack:** Flask, Ollama API, Web Speech API, Web Speech Synthesis

---

## 文件结构

| 文件 | 职责 |
|------|------|
| `server.py` | Flask后端，对话历史管理，Ollama代理 |
| `index.html` | 前端界面，语音输入/输出，对话展示 |

---

## Task 1: server.py 后端 API

**Files:**
- Create: `D:/deeplearning/LLMModel Deployment/server.py`

- [ ] **Step 1: 创建 server.py**

```python
from flask import Flask, request, jsonify, session
from flask_cors import CORS
import requests

app = Flask(__name__)
CORS(app)
app.secret_key = 'voice-chat-secret-key'

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "llama2"


@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    user_message = data.get('message', '')
    use_history = data.get('use_history', True)

    # 获取对话历史
    if use_history:
        history = session.get('history', [])
    else:
        history = []

    # 构建Ollama请求
    ollama_payload = {
        "model": MODEL_NAME,
        "messages": history + [{"role": "user", "content": user_message}],
        "stream": False
    }

    try:
        response = requests.post(OLLAMA_URL, json=ollama_payload, timeout=120)
        response.raise_for_status()
        result = response.json()

        assistant_message = result['message']['content']

        # 更新对话历史
        if use_history:
            history.append({"role": "user", "content": user_message})
            history.append({"role": "assistant", "content": assistant_message})
            session['history'] = history

        return jsonify({
            "response": assistant_message,
            "history": history
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/clear', methods=['POST'])
def clear_history():
    session.pop('history', None)
    return jsonify({"status": "cleared"})


@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
```

- [ ] **Step 2: 测试 server.py**

Run: `python D:/deeplearning/LLMModel\ Deployment/server.py`
Expected: Flask服务启动，无错误

- [ ] **Step 3: 验证 Ollama 连接**

在另一个终端运行：
```bash
curl -X POST http://localhost:5000/chat -H "Content-Type: application/json" -d "{\"message\":\"你好\"}"
```
Expected: 返回Ollama的回复JSON

- [ ] **Step 4: 提交**

```bash
git add D:/deeplearning/LLMModel\ Deployment/server.py
git commit -m "feat: add Flask backend for Ollama proxy"
```

---

## Task 2: index.html 前端界面

**Files:**
- Modify: `D:/deeplearning/LLMModel Deployment/index.html`

- [ ] **Step 1: 添加聊天容器样式**

在 `<style>` 末尾添加：

```css
/* 聊天区域 */
.chat-container {
    display: none;
    flex-direction: column;
    gap: 16px;
    max-height: 400px;
    overflow-y: auto;
    padding: 16px;
    margin-bottom: 16px;
    border-radius: 16px;
    background: var(--bg-secondary);
}

.chat-container.active {
    display: flex;
}

.message {
    max-width: 80%;
    padding: 12px 16px;
    border-radius: 16px;
    font-size: 0.938rem;
    line-height: 1.5;
    word-break: break-word;
}

.message.user {
    align-self: flex-end;
    background: linear-gradient(135deg, var(--accent), #4f46e5);
    color: white;
    border-bottom-right-radius: 4px;
}

.message.assistant {
    align-self: flex-start;
    background: var(--bg-card);
    border: 1px solid var(--border);
    color: var(--text-primary);
    border-bottom-left-radius: 4px;
}

.message.error {
    align-self: flex-start;
    background: rgba(239, 68, 68, 0.2);
    border: 1px solid var(--error);
    color: var(--error);
}

/* 发送按钮 */
.send-btn {
    width: 64px;
    height: 64px;
    border-radius: 16px;
    border: none;
    background: linear-gradient(135deg, var(--success), #16a34a);
    color: white;
    cursor: pointer;
    display: none;
    align-items: center;
    justify-content: center;
    transition: all 0.3s;
    flex-shrink: 0;
}

.send-btn.visible {
    display: flex;
}

.send-btn:hover {
    transform: scale(1.05);
    box-shadow: 0 8px 30px rgba(34, 197, 94, 0.4);
}

.send-btn:active {
    transform: scale(0.95);
}

.send-btn svg {
    width: 24px;
    height: 24px;
}
```

- [ ] **Step 2: 修改 HTML 结构**

找到 `<div class="input-card">`，替换为：

```html
<div class="input-card">
    <!-- 聊天消息容器 -->
    <div class="chat-container" id="chatContainer"></div>

    <div class="input-row">
        <div class="input-wrapper">
            <input
                type="text"
                id="textInput"
                placeholder="在此输入文字或按住下方按钮语音输入..."
                autocomplete="off"
            >
        </div>
        <button class="voice-btn" id="voiceBtn" title="按住说话">
            <svg class="mic-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/>
                <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
                <line x1="12" x2="12" y1="19" y2="22"/>
            </svg>
            <div class="sound-wave">
                <span></span>
                <span></span>
                <span></span>
                <span></span>
                <span></span>
            </div>
        </button>
        <button class="send-btn" id="sendBtn" title="发送">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <line x1="22" y1="2" x2="11" y2="13"/>
                <polygon points="22 2 15 22 11 13 2 9 22 2"/>
            </svg>
        </button>
    </div>

    <div class="status-bar">
        <div class="status-indicator" id="statusIndicator">
            <span class="status-dot"></span>
            <span id="statusText">准备就绪</span>
        </div>
        <div class="char-count">
            <span id="charCount">0</span> 字符
        </div>
    </div>
</div>
```

- [ ] **Step 3: 重写 JavaScript 对话逻辑**

替换 `<script>` 块：

```javascript
const voiceBtn = document.getElementById('voiceBtn');
const textInput = document.getElementById('textInput');
const statusIndicator = document.getElementById('statusIndicator');
const statusText = document.getElementById('statusText');
const charCount = document.getElementById('charCount');
const chatContainer = document.getElementById('chatContainer');
const sendBtn = document.getElementById('sendBtn');

let isRecording = false;
let recognition = null;
let isProcessing = false;

// 更新字符计数
function updateCharCount() {
    charCount.textContent = textInput.value.length;
}

textInput.addEventListener('input', updateCharCount);

// 添加消息到聊天容器
function addMessage(text, type) {
    const msg = document.createElement('div');
    msg.className = `message ${type}`;
    msg.textContent = text;
    chatContainer.appendChild(msg);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// TTS 播读
function speakText(text) {
    if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = 'zh-CN';
        utterance.rate = 1.0;
        utterance.pitch = 1.0;
        window.speechSynthesis.speak(utterance);
    }
}

// 发送消息到后端
async function sendMessage() {
    const message = textInput.value.trim();
    if (!message || isProcessing) return;

    isProcessing = true;
    textInput.value = '';
    updateCharCount();

    // 显示用户消息
    addMessage(message, 'user');

    // 隐藏输入框区域，显示聊天区域
    chatContainer.classList.add('active');

    // 更新状态
    statusText.textContent = '等待回复...';
    sendBtn.classList.remove('visible');

    try {
        const response = await fetch('http://localhost:5000/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: message })
        });

        const data = await response.json();

        if (data.error) {
            addMessage('错误: ' + data.error, 'error');
        } else {
            addMessage(data.response, 'assistant');
            speakText(data.response);
        }
    } catch (e) {
        addMessage('网络错误，请检查服务器是否运行', 'error');
    }

    isProcessing = false;
    statusText.textContent = '准备就绪';
}

// 初始化语音识别
function initSpeechRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
        statusText.textContent = '浏览器不支持语音识别';
        voiceBtn.style.opacity = '0.5';
        voiceBtn.style.pointerEvents = 'none';
        return;
    }

    recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = 'zh-CN';

    recognition.onstart = () => {
        isRecording = true;
        voiceBtn.classList.add('recording');
        statusIndicator.classList.add('listening');
        statusText.textContent = '正在聆听...';
    };

    recognition.onend = () => {
        if (isRecording) {
            recognition.start();
        } else {
            voiceBtn.classList.remove('recording');
            statusIndicator.classList.remove('listening');
            statusText.textContent = '准备就绪';
        }
    };

    recognition.onerror = (event) => {
        if (event.error === 'no-speech') return;
        isRecording = false;
        voiceBtn.classList.remove('recording');
        statusIndicator.classList.remove('listening');
        statusText.textContent = '识别出错，请重试';
    };

    recognition.onresult = (event) => {
        let finalTranscript = '';
        for (let i = event.resultIndex; i < event.results.length; i++) {
            if (event.results[i].isFinal) {
                finalTranscript += event.results[i][0].transcript;
            }
        }
        if (finalTranscript) {
            textInput.value += finalTranscript;
            updateCharCount();
        }
    };
}

// 开始录音
function startRecording() {
    if (!recognition) initSpeechRecognition();
    if (recognition) {
        try {
            recognition.start();
        } catch (e) {
            recognition.stop();
            setTimeout(() => recognition.start(), 100);
        }
    }
}

// 停止录音
function stopRecording() {
    isRecording = false;
    if (recognition) recognition.stop();
    voiceBtn.classList.remove('recording');
    statusIndicator.classList.remove('listening');
    statusText.textContent = '准备就绪';
}

// 输入框回车事件
textInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

// 输入框有文字时显示发送按钮
textInput.addEventListener('input', () => {
    sendBtn.classList.toggle('visible', textInput.value.trim().length > 0);
});

// 语音按钮点击
voiceBtn.addEventListener('click', (e) => {
    e.preventDefault();
    if (isRecording) {
        stopRecording();
    } else {
        startRecording();
    }
});

// 发送按钮点击
sendBtn.addEventListener('click', sendMessage);

// 初始化
initSpeechRecognition();
if (!('SpeechRecognition' in window) && !('webkitSpeechRecognition' in window)) {
    statusText.textContent = '请使用 Chrome 或 Edge 浏览器';
}
```

- [ ] **Step 4: 测试前端**

Run: 用浏览器打开 `D:/deeplearning/LLMModel Deployment/index.html`
Expected: 页面正常加载，显示聊天容器和发送按钮

- [ ] **Step 5: 测试完整流程**

1. 启动 server.py
2. 浏览器打开 index.html
3. 输入文字，点击发送
4. 观察聊天区域显示消息
5. 听到TTS播读

- [ ] **Step 6: 提交**

```bash
git add D:/deeplearning/LLMModel\ Deployment/index.html
git commit -m "feat: add chat UI with voice input and TTS output"
```

---

## Task 3: sound translation.py 优化整合

**Files:**
- Modify: `D:/deeplearning/LLMModel Deployment/sound translation.py`

- [ ] **Step 1: 添加 --server 模式**

在 `main()` 函数中修改，支持命令行参数：

```python
def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--server', action='store_true', help='启动HTTP服务器模式')
    parser.add_argument('--host', default='0.0.0.0')
    parser.add_argument('--port', type=int, default=5001)
    args = parser.parse_args()

    if args.server:
        start_http_server(args.host, args.port)
    else:
        # 原有的实时转写模式
        load_model()
        transcribe_thread = threading.Thread(target=transcription_loop, daemon=True)
        transcribe_thread.start()
        audio_capture_loop()
```

添加新函数：

```python
def start_http_server(host, port):
    """HTTP服务器模式 - 接收音频流，返回文字"""
    from flask import Flask, request, jsonify
    from flask_cors import CORS

    app = Flask(__name__)
    CORS(app)

    @app.route('/transcribe', methods=['POST'])
    def transcribe():
        if 'audio' not in request.files:
            return jsonify({'error': 'no audio'}), 400

        audio_file = request.files['audio']
        audio_data = audio_file.read()

        # 转换为numpy数组
        audio_np = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0

        result = model.transcribe(audio_np, language="zh", fp16=(device == "cuda"))
        return jsonify({'text': result['text']})

    @app.route('/health', methods=['GET'])
    def health():
        return jsonify({'status': 'ok'})

    print(f"启动 Whisper HTTP 服务器 {host}:{port}")
    app.run(host=host, port=port)

    print("\n程序已退出")
```

- [ ] **Step 2: 提交**

```bash
git add "D:/deeplearning/LLMModel Deployment/sound translation.py"
git commit -m "feat: add HTTP server mode to sound translation"
```

---

## 验证清单

- [ ] server.py 启动无错误
- [ ] `/chat` 接口返回 Ollama 回复
- [ ] index.html 显示聊天记录
- [ ] 语音输入正常转文字
- [ ] 模型回复显示在聊天区
- [ ] TTS 播读模型回复
- [ ] 多轮对话上下文保持

---

**Plan complete.**