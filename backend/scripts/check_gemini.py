"""Đo thời gian Gemini trả lời với từng mức "suy nghĩ" để tìm nguyên nhân lỗi "AI phản hồi quá lâu".

Chạy từ thư mục backend:  python scripts/check_gemini.py
Mỗi lần chạy tốn 3 lượt gọi Gemini. Không in API key ra màn hình.
"""
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings  # noqa: E402
from app.services.gemini import API_URL, build_prompt  # noqa: E402

DOAN_MAU = (
    "Chiều 6/12, UBND tỉnh công bố quyết định điều chỉnh địa giới hành chính của 15 phường, xã "
    "để thành lập khu kinh tế mới. Theo đại diện sở Nội vụ, phương án đã được lấy ý kiến người dân "
    "và Hội đồng nhân dân tỉnh thông qua tại kỳ họp gần nhất. Các chuyên gia cho rằng việc mở rộng "
    "sẽ thu hút thêm đầu tư, nhưng cũng cần lộ trình rõ ràng cho việc tái định cư. "
)
TIMEOUT = 120
CHUYEN_MUC = ["Kinh tế", "Công nghệ", "Sức khỏe", "Xã hội", "Thế giới", "Giáo dục", "Thể thao", "Pháp luật"]


def thu(settings, level):
    gen = {"temperature": 0.2, "responseMimeType": "application/json"}
    if level:
        gen["thinkingConfig"] = {"thinkingLevel": level}
    body = {"contents": [{"parts": [{"text": build_prompt("Bài thử", DOAN_MAU * 25, CHUYEN_MUC)}]}], "generationConfig": gen}
    url = API_URL.format(model=settings.gemini_model)
    headers = {"x-goog-api-key": settings.gemini_api_key, "Content-Type": "application/json"}
    t = time.time()
    try:
        r = requests.post(url, json=body, headers=headers, timeout=TIMEOUT)
    except requests.Timeout:
        return f"QUÁ {TIMEOUT} GIÂY, không có phản hồi"
    except requests.RequestException as e:
        return f"lỗi kết nối: {type(e).__name__}"
    giay = time.time() - t
    if r.status_code != 200:
        return f"HTTP {r.status_code} sau {giay:.1f}s: {r.text[:300]}"
    usage = r.json().get("usageMetadata", {})
    return (f"OK sau {giay:.1f}s (token suy nghĩ: {usage.get('thoughtsTokenCount', 0)}, "
            f"token trả lời: {usage.get('candidatesTokenCount', 0)})")


def main():
    s = get_settings()
    if not s.gemini_api_key:
        sys.exit("Chưa có GEMINI_API_KEY trong backend/.env")
    print(f"Model: {s.gemini_model} | REQUEST_TIMEOUT trong .env: {s.request_timeout}s | "
          f"GEMINI_THINKING_LEVEL trong .env: {s.gemini_thinking_level or '(trống)'}")
    for level in ("", "low", "minimal"):
        print(f"- Mức suy nghĩ {level or 'mặc định'}: ", end="", flush=True)
        print(thu(s, level))


if __name__ == "__main__":
    main()
