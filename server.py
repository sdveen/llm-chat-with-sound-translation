from flask import Flask, request, jsonify, session
from flask_cors import CORS
import requests
import os

app = Flask(__name__)
CORS(app)
app.secret_key = os.getenv('SECRET_KEY', 'fallback-dev-key')

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "llama2"


@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    user_message = data.get('message', '')
    use_history = data.get('use_history', True)

    # Validate input
    if not user_message or not isinstance(user_message, str):
        return jsonify({"error": "Message is required"}), 400
    user_message = user_message.strip()
    if len(user_message) == 0:
        return jsonify({"error": "Message cannot be empty"}), 400
    if len(user_message) > 10000:
        return jsonify({"error": "Message exceeds maximum length of 10000 characters"}), 400

    # 获取对话历史
    if use_history:
        history = session.get('history', [])
        # Limit history size (max 20 exchanges = 40 messages)
        if len(history) > 40:
            history = history[-40:]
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

        # Validate Ollama response structure
        if 'message' not in result or 'content' not in result.get('message', {}):
            return jsonify({"error": "Invalid response from Ollama"}), 500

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
        return jsonify({"error": "Internal server error"}), 500


@app.route('/clear', methods=['POST'])
def clear_history():
    session.pop('history', None)
    return jsonify({"status": "cleared"})


@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=os.getenv('FLASK_DEBUG', 'False') == 'True')