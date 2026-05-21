import whisper
import pyaudio
import numpy as np
import sys
import torch
import threading
import queue
import argparse

# 设置控制台编码
sys.stdout.reconfigure(encoding='utf-8')

# 设置设备 - 使用GPU
device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"使用设备: {device}")

# 音频参数
CHUNK = 1600  # 100ms per chunk for better real-time performance
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000


SILENCE_THRESHOLD = 500  # 静音阈值（int16）
SILENCE_FRAMES = 30  # 30个连续静音帧（3秒）触发结束检测

# 全局变量
audio_queue = queue.Queue()
is_running = threading.Event()
is_running.set()  # 设置为运行状态
model = None


def load_model():
    """后台加载模型"""
    global model
    print("加载 Whisper 模型...")
    model = whisper.load_model("base", device=device)
    print("模型加载完成")


def vad_detect(audio_data, silence_count):
    """简单的VAD检测 - 检测是否有声音"""
    audio_int16 = np.frombuffer(audio_data, dtype=np.int16)
    # 计算RMS能量
    rms = np.sqrt(np.mean(audio_int16.astype(np.float32)**2))
    return rms > 200, silence_count + 1 if rms < 200 else 0


def transcription_loop():
    """后台转录线程"""
    buffer = []
    silence_count = 0
    min_speech_frames = 15  # 至少1.5秒语音才转写

    while is_running.is_set():
        try:
            chunk = audio_queue.get(timeout=0.1)
        except queue.Empty:
            continue

        buffer.append(chunk)

        # VAD检测
        is_speech, silence_count = vad_detect(chunk, silence_count)

        # 检测语音结束（静音超过一定帧数且buffer有足够数据）
        if silence_count > SILENCE_FRAMES and len(buffer) >= min_speech_frames:
            # 合并所有音频数据
            audio_data = b''.join(buffer)
            audio_np = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0

            if len(audio_np) > 0:
                print(f"\n转录中（{len(audio_np)/RATE:.1f}秒）...", flush=True)

                # 在GPU上转录
                result = model.transcribe(audio_np, language="zh", fp16=(device=="cuda"))

                if result["text"].strip():
                    print(f"\r识别结果: {result['text']}", flush=True)
                else:
                    print(f"\r(未识别到语音)", flush=True)

            # 重置buffer
            buffer = []
            silence_count = 0


def audio_capture_loop():
    """音频采集线程"""
    p = pyaudio.PyAudio()

    # 列出可用设备（调试用）
    for i in range(p.get_device_count()):
        info = p.get_device_info_by_index(i)
        if info['maxInputChannels'] > 0:
            print(f"输入设备 {i}: {info['name']}")

    stream = p.open(
        format=FORMAT,
        channels=CHANNELS,
        rate=RATE,
        input=True,
        frames_per_buffer=CHUNK
    )

    print(f"\n开始实时语音识别（采样率: {RATE}Hz, Chunk: {CHUNK}）")
    print("说话后会自动识别，沉默3秒输出结果")
    print("按 Ctrl+C 退出\n")

    try:
        while is_running.is_set():
            data = stream.read(CHUNK, exception_on_overflow=False)
            audio_queue.put(data)
    except KeyboardInterrupt:
        pass
    finally:
        is_running.clear()
        stream.stop_stream()
        stream.close()
        p.terminate()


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


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--server', action='store_true', help='启动HTTP服务器模式')
    parser.add_argument('--host', default='0.0.0.0')
    parser.add_argument('--port', type=int, default=5001)
    args = parser.parse_args()

    if args.server:
        load_model()  # Load model first before starting server
        start_http_server(args.host, args.port)
    else:
        # 原有的实时转写模式
        load_model()
        transcribe_thread = threading.Thread(target=transcription_loop, daemon=True)
        transcribe_thread.start()
        audio_capture_loop()

    print("\n程序已退出")


if __name__ == "__main__":
    main()