"""Tách nguyên nhân Gemini chậm: do đường mạng tới Google hay do model.

Chạy từ thư mục backend:  python scripts/check_mang.py
Tốn tối đa 3 lượt gọi tạo nội dung rất ngắn. Không in API key ra màn hình.
"""
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings  # noqa: E402

BASE = "https://generativelanguage.googleapis.com/v1beta"
TIMEOUT = 90


def do(label, method, url, headers, body=None):
    print(f"- {label}: ", end="", flush=True)
    t = time.time()
    try:
        r = requests.request(method, url, json=body, headers=headers, timeout=TIMEOUT)
    except requests.Timeout:
        print(f"QUÁ {TIMEOUT} GIÂY")
        return
    except requests.RequestException as e:
        print(f"lỗi kết nối sau {time.time() - t:.1f}s: {type(e).__name__}")
        return
    giay = time.time() - t
    if r.status_code == 200:
        print(f"OK sau {giay:.1f}s")
    else:
        print(f"HTTP {r.status_code} sau {giay:.1f}s: {r.text[:200]}")


def main():
    s = get_settings()
    h = {"x-goog-api-key": s.gemini_api_key, "Content-Type": "application/json"}
    ngan = {"contents": [{"parts": [{"text": "Trả lời đúng một chữ: OK"}]}],
            "generationConfig": {"thinkingConfig": {"thinkingLevel": "low"}}}
    print(f"Model trong .env: {s.gemini_model}")
    do("1. Chỉ hỏi danh sách model (không tạo nội dung, đo đường mạng)", "GET", f"{BASE}/models?pageSize=1", h)
    do("2. Embedding 1 câu", "POST", f"{BASE}/models/{s.embedding_model}:embedContent", h,
       {"content": {"parts": [{"text": "xin chào"}]}, "outputDimensionality": 8})
    do(f"3. {s.gemini_model} trả lời 1 chữ", "POST", f"{BASE}/models/{s.gemini_model}:generateContent", h, ngan)
    for m in ("gemini-3.6-flash", "gemini-3.5-flash-lite"):
        do(f"4. {m} trả lời 1 chữ (so sánh)", "POST", f"{BASE}/models/{m}:generateContent", h, ngan)


if __name__ == "__main__":
    main()
