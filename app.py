import os
import shutil
from typing import List

import gradio as gr

from knowledge_base import (
    delete_lore_entry,
    ensure_data_dirs,
    index_folklore,
    list_folklore_files,
    list_lore_entries,
    retrieve_folklore,
    save_folklore_file,
    save_lore_entry,
)
from story_engine import (
    DEFAULT_MODEL,
    continue_interactive_story,
    generate_full_story,
    start_interactive_story,
)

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


def seed_examples_if_empty() -> None:
    """Nếu thư mục con trong ./data/ đang trống, tự động copy file mẫu từ ./examples/ sang."""
    examples_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "examples")
    if not os.path.isdir(examples_root):
        return

    dirs = ensure_data_dirs()
    for sub in ("style_samples", "lorebook", "folklore"):
        src_dir = os.path.join(examples_root, sub)
        dst_dir = dirs.get(sub)
        if not dst_dir or not os.path.isdir(src_dir):
            continue
        existing = [
            f for f in os.listdir(dst_dir)
            if not f.startswith(".") and os.path.isfile(os.path.join(dst_dir, f))
        ]
        if not existing:
            for fname in os.listdir(src_dir):
                src_file = os.path.join(src_dir, fname)
                if os.path.isfile(src_file):
                    shutil.copy2(src_file, os.path.join(dst_dir, fname))


def _get_lore_names() -> List[str]:
    return [item["name"] for item in list_lore_entries()]


def _get_lore_table() -> List[List[str]]:
    return [
        [
            item.get("id", ""),
            item.get("name", ""),
            item.get("category", ""),
            item.get("description", ""),
            item.get("traits_or_rules", ""),
        ]
        for item in list_lore_entries()
    ]


def _get_folklore_summary() -> str:
    files = list_folklore_files()
    if not files:
        return "*(Chưa có file tư liệu nào trong `./data/folklore/`.)*"
    return "\n".join(f"- `{f}`" for f in files)


def refresh_lore_ui():
    names = _get_lore_names()
    table = _get_lore_table()
    return gr.update(choices=names), table


def handle_save_lore(entry_id, name, category, description, traits):
    try:
        saved = save_lore_entry(name, category, description, traits, entry_id=entry_id)
        msg = f"✅ Đã lưu mục Lorebook: **{saved['name']}** (`{saved['id']}.json`)"
    except Exception as exc:
        msg = f"❌ Lỗi: {exc}"
    return msg, _get_lore_table(), gr.update(choices=_get_lore_names())


def handle_delete_lore(target):
    ok = delete_lore_entry(target)
    msg = (
        f"🗑️ Đã xóa mục `{target}`."
        if ok
        else f"⚠️ Không tìm thấy mục `{target}` để xóa."
    )
    return msg, _get_lore_table(), gr.update(choices=_get_lore_names())


def handle_upload_folklore(files):
    if not files:
        return "⚠️ Vui lòng chọn ít nhất 1 file .txt hoặc .md.", _get_folklore_summary()
    dirs = ensure_data_dirs()
    count = 0
    for file_obj in files:
        src_path = file_obj.name if hasattr(file_obj, "name") else str(file_obj)
        fname = os.path.basename(src_path)
        if fname.lower().endswith((".txt", ".md")):
            shutil.copy2(src_path, os.path.join(dirs["folklore"], fname))
            count += 1
    return f"✅ Đã tải lên {count} file vào `./data/folklore/`.", _get_folklore_summary()


def handle_paste_folklore(filename, content):
    if not filename or not content or not content.strip():
        return "⚠️ Vui lòng nhập cả tên file và nội dung tư liệu.", _get_folklore_summary()
    fpath = save_folklore_file(filename, content)
    return f"✅ Đã lưu tư liệu tại `{fpath}`.", _get_folklore_summary()


def handle_reindex_folklore():
    return index_folklore(force=True)


def handle_test_rag(query):
    if not query or not query.strip():
        return "Vui lòng nhập từ khóa hoặc câu truy vấn để thử nghiệm."
    res = retrieve_folklore(query.strip(), top_k=3)
    return res if res else "Không tìm thấy đoạn tư liệu phù hợp (hoặc kho tư liệu đang trống)."


def run_compose(
    idea,
    subgenre,
    model_name,
    temperature,
    selected_lore,
    use_folklore_rag,
    enable_critic,
    mode,
    skip_edit,
):
    if mode.startswith("Viết trọn vẹn"):
        for status, story, notes, files in generate_full_story(
            idea,
            subgenre,
            model_name,
            temperature,
            selected_lore,
            use_folklore_rag,
            enable_critic,
            skip_edit,
        ):
            yield (
                status,
                story,
                notes,
                files,
                {},
                gr.update(choices=[], value=None),
                gr.update(visible=False),
            )
    else:
        for status, story, notes, state, choices_upd, box_upd in start_interactive_story(
            idea,
            subgenre,
            model_name,
            temperature,
            selected_lore,
            use_folklore_rag,
        ):
            yield status, story, notes, None, state, choices_upd, box_upd


def build_ui() -> gr.Blocks:
    seed_examples_if_empty()
    model_options = list(MODEL_CHOICES)
    if DEFAULT_MODEL not in model_options:
        model_options.insert(0, DEFAULT_MODEL)

    with gr.Blocks(title="Xưởng Viết Truyện Ngắn Kinh Dị AI v2.0") as demo:
        gr.Markdown(
            "# 🕯️ Xưởng Viết Truyện Ngắn Kinh Dị AI v2.0\n"
            "Hệ thống sáng tác truyện ngắn kinh dị tiếng Việt qua Ollama: "
            "**Lorebook** + **RAG Dân gian** + **Critic Loop** + **Truyện Tương Tác** + **Xuất `.md/.docx/.epub`**."
        )

        interactive_state = gr.State({})

        with gr.Tabs():
            # ==========================================
            # TAB 1: SÁNG TÁC TRUYỆN
            # ==========================================
            with gr.Tab("🕯️ Sáng tác Truyện"):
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
                            label="Mô hình Ollama (nhập tên model tự train nếu có)",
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

                        with gr.Row():
                            lore_selector = gr.CheckboxGroup(
                                label="Chọn thực thể từ Sổ tay Vũ trụ (Lorebook)",
                                choices=_get_lore_names(),
                            )
                            refresh_lore_btn = gr.Button("🔄 Làm mới Lorebook", size="sm")

                        use_rag_cb = gr.Checkbox(
                            label="Bật RAG Kho tư liệu Dân gian",
                            value=True,
                        )
                        enable_critic_cb = gr.Checkbox(
                            label="Bật bước Phản biện & Tự sửa lỗi (Critic Loop)",
                            value=True,
                        )
                        mode_radio = gr.Radio(
                            label="Chế độ sáng tác",
                            choices=[
                                "Viết trọn vẹn 1 mạch",
                                "Truyện tương tác - Dừng ở Hồi 3",
                            ],
                            value="Viết trọn vẹn 1 mạch",
                        )
                        skip_edit_cb = gr.Checkbox(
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

                        # Khối điều khiển Tương tác (ẩn cho tới khi dừng ở Hồi 3)
                        with gr.Group(visible=False) as interactive_box:
                            gr.Markdown("### 🔀 Chọn lối đi cho Hồi 4")
                            choice_radio = gr.Radio(
                                label="Các phương án gợi ý",
                                choices=[],
                            )
                            custom_choice_tb = gr.Textbox(
                                label="Hoặc tự nhập hành động của nhân vật",
                                placeholder="Để trống nếu dùng phương án đã chọn ở trên...",
                                lines=2,
                            )
                            continue_btn = gr.Button(
                                "Tiếp tục viết Hồi 4", variant="secondary"
                            )

                    with gr.Column(scale=2):
                        with gr.Tabs():
                            with gr.Tab("📖 Truyện Hoàn Chỉnh"):
                                story_output = gr.Markdown(
                                    value="*Truyện hoàn chỉnh sẽ hiển thị tại đây...*"
                                )
                            with gr.Tab("🗂️ Dàn ý & Báo cáo Phản biện (Critic)"):
                                notes_output = gr.Markdown(
                                    value="*Ý tưởng, Dàn ý 4 hồi và Báo cáo Critic sẽ hiển thị tại đây...*"
                                )
                        export_files = gr.Files(
                            label="📥 Tải truyện (.md, .docx, .epub)"
                        )

                refresh_lore_btn.click(
                    fn=lambda: gr.update(choices=_get_lore_names()),
                    inputs=[],
                    outputs=[lore_selector],
                )

                generate_btn.click(
                    fn=run_compose,
                    inputs=[
                        idea_input,
                        subgenre_input,
                        model_input,
                        temperature_input,
                        lore_selector,
                        use_rag_cb,
                        enable_critic_cb,
                        mode_radio,
                        skip_edit_cb,
                    ],
                    outputs=[
                        status_box,
                        story_output,
                        notes_output,
                        export_files,
                        interactive_state,
                        choice_radio,
                        interactive_box,
                    ],
                )

                continue_btn.click(
                    fn=continue_interactive_story,
                    inputs=[
                        interactive_state,
                        choice_radio,
                        custom_choice_tb,
                        model_input,
                        temperature_input,
                        skip_edit_cb,
                    ],
                    outputs=[
                        status_box,
                        story_output,
                        notes_output,
                        export_files,
                        interactive_box,
                    ],
                )

            # ==========================================
            # TAB 2: SỔ TAY VŨ TRỤ (LOREBOOK)
            # ==========================================
            with gr.Tab("📓 Sổ tay Vũ trụ (Lorebook)"):
                gr.Markdown(
                    "Lưu trữ nhân vật cố định, địa danh ma ám và quy tắc vũ trụ kinh dị "
                    "vào `./data/lorebook/`."
                )
                lore_table = gr.Dataframe(
                    headers=["ID", "Tên", "Phân loại", "Mô tả", "Đặc điểm / Quy tắc"],
                    value=_get_lore_table(),
                    interactive=False,
                )
                with gr.Row():
                    with gr.Column():
                        lore_id_tb = gr.Textbox(
                            label="ID (để trống nếu tạo mới, hoặc nhập ID cũ để cập nhật)",
                            placeholder="vi_du_ong_ba_tu",
                        )
                        lore_name_tb = gr.Textbox(label="Tên thực thể *")
                        lore_cat_dd = gr.Dropdown(
                            label="Phân loại",
                            choices=["Nhân vật", "Địa danh", "Quy tắc"],
                            value="Nhân vật",
                        )
                        lore_desc_tb = gr.Textbox(label="Mô tả ngắn", lines=3)
                        lore_traits_tb = gr.Textbox(
                            label="Đặc điểm tâm lý / Quy tắc bắt buộc", lines=3
                        )
                        save_lore_btn = gr.Button("💾 Lưu vào Lorebook", variant="primary")
                    with gr.Column():
                        delete_lore_tb = gr.Textbox(
                            label="Nhập ID hoặc Tên cần xóa"
                        )
                        delete_lore_btn = gr.Button("🗑️ Xóa mục Lorebook")
                        lore_status = gr.Markdown("")

                save_lore_btn.click(
                    fn=handle_save_lore,
                    inputs=[
                        lore_id_tb,
                        lore_name_tb,
                        lore_cat_dd,
                        lore_desc_tb,
                        lore_traits_tb,
                    ],
                    outputs=[lore_status, lore_table, lore_selector],
                )
                delete_lore_btn.click(
                    fn=handle_delete_lore,
                    inputs=[delete_lore_tb],
                    outputs=[lore_status, lore_table, lore_selector],
                )

            # ==========================================
            # TAB 3: KHO TƯ LIỆU DÂN GIAN (RAG FOLKLORE)
            # ==========================================
            with gr.Tab("📚 Kho tư liệu Dân gian (RAG Folklore)"):
                gr.Markdown(
                    "Quản lý tư liệu văn hóa, phong tục, truyền thuyết Việt Nam trong `./data/folklore/` "
                    "và đánh chỉ mục vector bằng `bge-m3`."
                )
                with gr.Row():
                    with gr.Column():
                        folklore_list_md = gr.Markdown(value=_get_folklore_summary())
                        upload_folklore = gr.File(
                            label="Tải lên file .txt / .md",
                            file_count="multiple",
                            file_types=[".txt", ".md"],
                        )
                        upload_btn = gr.Button("📤 Lưu file tải lên")

                        paste_name_tb = gr.Textbox(
                            label="Hoặc tạo file mới (tên file, ví dụ: ma_lai_rut_ruot.md)"
                        )
                        paste_content_tb = gr.Textbox(
                            label="Nội dung tư liệu dân gian", lines=5
                        )
                        paste_btn = gr.Button("💾 Lưu đoạn văn thành file")

                    with gr.Column():
                        reindex_btn = gr.Button(
                            "⚡ Cập nhật / Đánh chỉ mục RAG (bge-m3)", variant="primary"
                        )
                        folklore_status = gr.Markdown("")
                        test_query_tb = gr.Textbox(
                            label="Thử nghiệm truy vấn RAG",
                            placeholder="Ví dụ: nghi thức gọi hồn hoặc truyền thuyết ma da vùng sông nước...",
                        )
                        test_rag_btn = gr.Button("🔍 Tìm thử tư liệu")
                        test_rag_out = gr.Markdown("")

                upload_btn.click(
                    fn=handle_upload_folklore,
                    inputs=[upload_folklore],
                    outputs=[folklore_status, folklore_list_md],
                )
                paste_btn.click(
                    fn=handle_paste_folklore,
                    inputs=[paste_name_tb, paste_content_tb],
                    outputs=[folklore_status, folklore_list_md],
                )
                reindex_btn.click(
                    fn=handle_reindex_folklore,
                    inputs=[],
                    outputs=[folklore_status],
                )
                test_rag_btn.click(
                    fn=handle_test_rag,
                    inputs=[test_query_tb],
                    outputs=[test_rag_out],
                )

    return demo


if __name__ == "__main__":
    app = build_ui()
    raw_auth = os.getenv("GRADIO_AUTH", "").strip()
    auth_arg = None
    if ":" in raw_auth:
        user, password = raw_auth.split(":", 1)
        if user and password:
            auth_arg = (user, password)
    share_flag = os.getenv("GRADIO_SHARE", "true").strip().lower() not in ("0", "false", "no")
    from knowledge_base import ensure_data_dirs

    dirs = ensure_data_dirs()
    allowed_paths = sorted(
        {
            os.path.abspath(dirs["outputs"]),
            os.path.realpath(dirs["outputs"]),
            os.path.dirname(os.path.abspath(dirs["outputs"])),
            os.path.dirname(os.path.realpath(dirs["outputs"])),
        }
    )
    app.launch(share=share_flag, debug=True, auth=auth_arg, allowed_paths=allowed_paths)
