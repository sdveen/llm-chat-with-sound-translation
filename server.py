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