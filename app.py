import os
import re
from datetime import datetime
from typing import Generator, Tuple

import gradio as gr
import requests

from prompts import (
    PROMPT_BRAINSTORM,
    PROMPT_EDIT,
    PROMPT_OUTLINE,
    PROMPT_WRITE_ACT,
    SYSTEM_BASE,
)

# Portable configuration via environment variables
DATA_DIR = os.getenv("STORY_DATA_DIR", "./data")
STYLE_SAMPLES_DIR = os.path.join(DATA_DIR, "style_samples")
OUTPUTS_DIR = os.path.join(DATA_DIR, "outputs")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/chat")
DEFAULT_MODEL = os.getenv("MODEL_NAME", "gemma4:12b")

# Ensure local data directories exist
os.makedirs(STYLE_SAMPLES_DIR, exist_ok=True)
os.makedirs(OUTPUTS_DIR, exist_ok=True)

SUBGENRES = [
    "Kinh dị tâm lý (Psychological Horror)",
    "Tâm linh / Dân gian Việt Nam",
    "Kinh dị không gian kín / Cô lập",
    "Siêu nhiên / Bí ẩn đô thị (Urban Legend)",
    "Kinh dị vũ trụ / Không xác định (Cosmic Horror)",
]

MODEL_CHOICES = [
    "gemma4:12b",
    "qwen3:14b",
    "qwen3.5:9b",
    "qwen3:8b",
]


def load_style_samples(max_chars: int = 2500) -> str:
    """Đọc các file văn mẫu (.txt, .md) trong thư mục style_samples."""
    if not os.path.exists(STYLE_SAMPLES_DIR):
        return (
            "Chưa có văn mẫu riêng. Hãy viết bằng văn phong văn học Việt Nam tự nhiên, "
            "giàu chi tiết giác quan, nhịp văn chậm rãi, căng thẳng ngầm."
        )

    samples = []
    total_len = 0
    for fname in sorted(os.listdir(STYLE_SAMPLES_DIR)):
        if not fname.lower().endswith((".txt", ".md")):
            continue
        fpath = os.path.join(STYLE_SAMPLES_DIR, fname)
        if not os.path.isfile(fpath):
            continue
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                content = f.read().strip()
            if not content:
                continue
            remaining = max_chars - total_len
            if remaining <= 0:
                break
            snippet = content[:remaining]
            samples.append(f"--- Mẫu: {fname} ---\n{snippet}")
            total_len += len(snippet)
        except OSError:
            continue

    if not samples:
        return (
            "Chưa có văn mẫu riêng. Hãy viết bằng văn phong văn học Việt Nam tự nhiên, "
            "giàu chi tiết giác quan, nhịp văn chậm rãi, căng thẳng ngầm."
        )

    return "\n\n".join(samples)


def call_ollama(
    user_prompt: str,
    model_name: str,
    temperature: float = 0.8,
    system_prompt: str = SYSTEM_BASE,
) -> str:
    """Gọi Ollama API chuẩn (/api/chat) bằng requests."""
    payload = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "think": False,
        "options": {
            "temperature": float(temperature),
            "top_p": 0.85,
            "num_ctx": 8192,
        },
    }

    try:
        resp = requests.post(OLLAMA_URL, json=payload, timeout=300)
        resp.raise_for_status()
    except requests.exceptions.ConnectionError as exc:
        raise RuntimeError(
            f"Không thể kết nối tới Ollama tại {OLLAMA_URL}. "
            "Vui lòng kiểm tra xem dịch vụ `ollama serve` đã được khởi động chưa."
        ) from exc
    except requests.exceptions.Timeout as exc:
        raise RuntimeError(
            "Quá thời gian chờ phản hồi từ Ollama (timeout 300s). "
            "Hãy thử lại hoặc chọn model nhẹ hơn."
        ) from exc
    except requests.exceptions.RequestException as exc:
        raise RuntimeError(f"Lỗi khi gọi Ollama API: {exc}") from exc

    data = resp.json()
    text = data.get("message", {}).get("content", "")
    # Fallback lọc sạch thẻ <think> nếu model vẫn sinh ra
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    return text


def _sanitize_filename(title: str) -> str:
    """Làm sạch tên truyện để tạo tên file an toàn."""
    # Loại bỏ dấu # và khoảng trắng thừa
    cleaned = title.lstrip("#").strip()
    # Giữ lại chữ cái (kể cả tiếng Việt có dấu), số, khoảng trắng, gạch ngang
    cleaned = re.sub(r"[^\w\s-]", "", cleaned, flags=re.UNICODE)
    cleaned = re.sub(r"[\s]+", "_", cleaned).strip("_")
    if not cleaned:
        cleaned = "Truyen_Kinh_Di"
    return cleaned[:60]


def save_story(story_text: str) -> str:
    """Lưu truyện hoàn chỉnh vào thư mục outputs dưới dạng .md."""
    os.makedirs(OUTPUTS_DIR, exist_ok=True)
    first_line = story_text.strip().splitlines()[0] if story_text.strip() else ""
    if first_line.startswith("#"):
        title_part = _sanitize_filename(first_line)
    else:
        title_part = "Truyen_Kinh_Di"

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{title_part}.md"
    filepath = os.path.join(OUTPUTS_DIR, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(story_text.strip() + "\n")

    return filepath


def generate_horror_story(
    idea: str,
    subgenre: str,
    model_name: str,
    temperature: float,
    skip_edit: bool,
) -> Generator[Tuple[str, str, str], None, None]:
    """Pipeline 4 bước sáng tác truyện ngắn kinh dị, yield trạng thái theo thời gian thực."""
    if not idea or not idea.strip():
        yield "Vui lòng nhập ý tưởng ban đầu trước khi sáng tác.", "", ""
        return

    chosen_model = (model_name or DEFAULT_MODEL).strip()
    style_sample = load_style_samples()

    try:
        # Bước 1/4: Brainstorm
        yield "⏳ Bước 1/4: Đang phát triển ý tưởng & cú lật (Brainstorm)...", "", ""
        brainstorm_prompt = PROMPT_BRAINSTORM.format(
            idea=idea.strip(),
            subgenre=subgenre,
        )
        brainstorm_text = call_ollama(brainstorm_prompt, chosen_model, temperature)
        notes_output = f"## 1. Ý tưởng & Cú lật\n\n{brainstorm_text}"
        yield "✅ Bước 1/4 hoàn tất. ⏳ Bước 2/4: Đang lập hồ sơ nhân vật & dàn ý 4 hồi...", "", notes_output

        # Bước 2/4: Outline
        outline_prompt = PROMPT_OUTLINE.format(brainstorm_result=brainstorm_text)
        outline_text = call_ollama(outline_prompt, chosen_model, temperature)
        notes_output = f"{notes_output}\n\n---\n\n## 2. Dàn ý 4 hồi\n\n{outline_text}"
        yield "✅ Bước 2/4 hoàn tất. ⏳ Bước 3/4: Đang chuẩn bị viết bản nháp...", "", notes_output

        # Bước 3/4: Viết lần lượt Hồi 1 -> Hồi 4
        acts = []
        for act_num in range(1, 5):
            yield (
                f"⏳ Bước 3/4: Đang viết Hồi {act_num}/4...",
                "\n\n".join(acts),
                notes_output,
            )
            full_prev = "\n\n".join(acts)
            sliding_prev = (
                full_prev[-2500:]
                if full_prev
                else "(Đây là Hồi 1, chưa có nội dung trước đó.)"
            )
            act_prompt = PROMPT_WRITE_ACT.format(
                act_num=act_num,
                outline=outline_text,
                style_sample=style_sample,
                previous_text=sliding_prev,
            )
            act_text = call_ollama(act_prompt, chosen_model, temperature)
            acts.append(act_text)

        draft_text = "\n\n".join(acts).strip()

        # Bước 4/4: Biên tập
        if skip_edit:
            final_story = f"# Truyện Ngắn Kinh Dị\n\n{draft_text}"
            saved_path = save_story(final_story)
            yield (
                f"🎉 Hoàn tất (đã bỏ qua bước biên tập)! Đã lưu tại: `{saved_path}`",
                final_story,
                notes_output,
            )
        else:
            yield (
                "⏳ Bước 4/4: Đang biên tập câu chữ, nhịp điệu và đặt tên truyện...",
                draft_text,
                notes_output,
            )
            edit_prompt = PROMPT_EDIT.format(draft_text=draft_text)
            final_story = call_ollama(
                edit_prompt, chosen_model, max(0.3, float(temperature) - 0.15)
            )
            saved_path = save_story(final_story)
            yield (
                f"🎉 Hoàn tất! Truyện đã được lưu tự động tại: `{saved_path}`",
                final_story,
                notes_output,
            )

    except Exception as exc:
        yield f"❌ Lỗi: {exc}", "", ""


def build_ui() -> gr.Blocks:
    model_options = list(MODEL_CHOICES)
    if DEFAULT_MODEL not in model_options:
        model_options.insert(0, DEFAULT_MODEL)

    with gr.Blocks(title="Xưởng Viết Truyện Ngắn Kinh Dị AI") as demo:
        gr.Markdown(
            "# 🕯️ Xưởng Viết Truyện Ngắn Kinh Dị AI\n"
            "Sáng tác truyện ngắn kinh dị tiếng Việt theo quy trình 4 bước qua Ollama "
            "(Brainstorm → Dàn ý 4 hồi → Viết nháp → Biên tập)."
        )

        with gr.Row():
            with gr.Column(scale=1):
                idea_input = gr.Textbox(
                    label="Ý tưởng ban đầu (1 - 3 câu)",
                    placeholder="Ví dụ: Một người trực ca đêm tại chung cư cũ phát hiện thang máy luôn dừng ở tầng 4 lúc 2 giờ sáng, dù tòa nhà không có tầng 4...",
                    lines=4,
                )
                subgenre_input = gr.Dropdown(
                    label="Thể loại kinh dị",
                    choices=SUBGENRES,
                    value=SUBGENRES[0],
                )
                model_input = gr.Dropdown(
                    label="Mô hình Ollama (tối ưu cho GPU T4 15-16GB VRAM)",
                    choices=model_options,
                    value=DEFAULT_MODEL,
                    allow_custom_value=True,
                )
                temperature_input = gr.Slider(
                    label="Temperature (độ sáng tạo)",
                    minimum=0.3,
                    maximum=1.1,
                    step=0.05,
                    value=0.8,
                )
                skip_edit_input = gr.Checkbox(
                    label="Bỏ qua bước Biên tập (chạy nhanh hơn)",
                    value=False,
                )
                generate_btn = gr.Button("Bắt đầu sáng tác", variant="primary")
                status_box = gr.Textbox(
                    label="Trạng thái",
                    value="Sẵn sàng.",
                    interactive=False,
                    lines=2,
                )

            with gr.Column(scale=2):
                with gr.Tabs():
                    with gr.Tab("Truyện Hoàn Chỉnh"):
                        story_output = gr.Markdown(
                            value="*Truyện hoàn chỉnh sẽ hiển thị tại đây...*"
                        )
                    with gr.Tab("Ý tưởng & Dàn ý"):
                        notes_output = gr.Markdown(
                            value="*Phần phát triển ý tưởng và dàn ý 4 hồi sẽ hiển thị tại đây...*"
                        )

        generate_btn.click(
            fn=generate_horror_story,
            inputs=[
                idea_input,
                subgenre_input,
                model_input,
                temperature_input,
                skip_edit_input,
            ],
            outputs=[status_box, story_output, notes_output],
        )

    return demo


if __name__ == "__main__":
    app = build_ui()
    app.launch(share=True, debug=True)
