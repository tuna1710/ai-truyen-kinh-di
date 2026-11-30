import json
import os
import re
from typing import Any, Dict, Generator, List, Optional, Tuple

import gradio as gr

from exporter import export_story
from knowledge_base import (
    build_lore_context,
    ensure_data_dirs,
    load_style_samples,
    retrieve_folklore,
)
from llm_client import chat_completion
from prompts import (
    PROMPT_BRAINSTORM,
    PROMPT_CRITIC,
    PROMPT_EDIT,
    PROMPT_INTERACTIVE_CHOICES,
    PROMPT_OUTLINE,
    PROMPT_REWRITE_ACT,
    PROMPT_WRITE_ACT,
    PROMPT_WRITE_ACT_4_BRANCH,
    SYSTEM_BASE,
)

DEFAULT_MODEL = os.getenv("MODEL_NAME", "gemma4:12b")


def _autosave_draft(acts: List[str]) -> None:
    """Lưu tạm bản nháp vào ./data/outputs/_autosave_last_draft.md sau mỗi hồi."""
    if not acts:
        return
    try:
        outputs_dir = ensure_data_dirs()["outputs"]
        autosave_path = os.path.join(outputs_dir, "_autosave_last_draft.md")
        with open(autosave_path, "w", encoding="utf-8") as f:
            f.write("\n\n".join(acts).strip() + "\n")
    except OSError:
        pass


def _truncate_text(text: str, max_chars: int, from_end: bool = False) -> str:
    """Giới hạn độ dài ngữ cảnh theo ký tự để tránh tràn context window."""
    if not text or len(text) <= max_chars:
        return text
    if from_end:
        return "...\n" + text[-max_chars:]
    return text[:max_chars] + "\n..."


def _extract_json_block(text: str) -> Optional[Dict[str, Any]]:
    """Trích xuất và parse JSON an toàn từ phản hồi của LLM."""
    if not text:
        return None
    # Thử parse trực tiếp
    try:
        return json.loads(text.strip())
    except Exception:
        pass
    # Thử tìm block {...}
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except Exception:
            return None
    return None


def _prepare_contexts(
    idea: str,
    selected_lore: Optional[List[str]],
    use_folklore_rag: bool,
) -> Tuple[str, str, str]:
    style_sample = load_style_samples()
    lore_context = build_lore_context(selected_lore)
    folklore_context = "(Không bật tra cứu kho tư liệu dân gian.)"
    if use_folklore_rag:
        retrieved = retrieve_folklore(idea, top_k=3)
        folklore_context = (
            retrieved
            if retrieved
            else "(Kho tư liệu dân gian hiện đang trống hoặc chưa có đoạn phù hợp.)"
        )
    return style_sample, lore_context, folklore_context


def generate_full_story(
    idea: str,
    subgenre: str,
    model_name: str,
    temperature: float,
    selected_lore: Optional[List[str]],
    use_folklore_rag: bool,
    enable_critic: bool,
    skip_edit: bool,
) -> Generator[Tuple[str, str, str, Optional[List[str]]], None, None]:
    """Chế độ viết trọn vẹn 1 mạch (kèm tùy chọn Critic Loop & Export 3 định dạng)."""
    if not idea or not idea.strip():
        yield "Vui lòng nhập ý tưởng ban đầu trước khi sáng tác.", "", "", None
        return

    chosen_model = (model_name or DEFAULT_MODEL).strip()

    try:
        yield "⏳ Đang nạp Văn mẫu, Lorebook & tra cứu Kho Dân gian (RAG)...", "", "", None
        style_sample, lore_context, folklore_context = _prepare_contexts(
            idea, selected_lore, use_folklore_rag
        )

        # Bước 1: Brainstorm
        yield "⏳ Bước 1/4: Đang phát triển ý tưởng & cú lật (Brainstorm)...", "", "", None
        brainstorm_prompt = PROMPT_BRAINSTORM.format(
            idea=idea.strip(),
            subgenre=subgenre,
            lore_context=lore_context,
            folklore_context=folklore_context,
        )
        brainstorm_text = chat_completion(
            brainstorm_prompt, chosen_model, temperature, SYSTEM_BASE
        )
        notes_output = f"## 1. Ý tưởng & Cú lật\n\n{brainstorm_text}"
        if use_folklore_rag and folklore_context and not folklore_context.startswith("("):
            notes_output += f"\n\n---\n\n## 📚 Tư liệu Dân gian đã trích xuất\n\n{folklore_context}"

        yield "✅ Bước 1/4 hoàn tất. ⏳ Bước 2/4: Đang lập dàn ý 4 hồi...", "", notes_output, None

        # Bước 2: Outline
        outline_prompt = PROMPT_OUTLINE.format(
            brainstorm_result=brainstorm_text,
            lore_context=lore_context,
            folklore_context=folklore_context,
        )
        outline_text = chat_completion(
            outline_prompt, chosen_model, temperature, SYSTEM_BASE
        )
        notes_output = f"{notes_output}\n\n---\n\n## 2. Dàn ý 4 hồi\n\n{outline_text}"
        yield "✅ Bước 2/4 hoàn tất. ⏳ Bước 3/4: Đang viết bản nháp...", "", notes_output, None

        # Bước 3: Viết Hồi 1 -> Hồi 4
        acts: List[str] = []
        for act_num in range(1, 5):
            yield (
                f"⏳ Bước 3/4: Đang viết Hồi {act_num}/4...",
                "\n\n".join(acts),
                notes_output,
                None,
            )
            full_prev = "\n\n".join(acts)
            sliding_prev = (
                full_prev[-2500:]
                if full_prev
                else "(Đây là Hồi 1, chưa có nội dung trước đó.)"
            )
            act_prompt = PROMPT_WRITE_ACT.format(
                act_num=act_num,
                outline=_truncate_text(outline_text, 2500),
                lore_context=_truncate_text(lore_context, 1500),
                folklore_context=_truncate_text(folklore_context, 1500),
                style_sample=_truncate_text(style_sample, 1800),
                previous_text=sliding_prev,
            )
            act_text = chat_completion(
                act_prompt, chosen_model, temperature, SYSTEM_BASE
            )
            acts.append(act_text)
            _autosave_draft(acts)

        # Bước 3.5: Critic Loop
        if enable_critic:
            yield (
                "⏳ Bước 3.5: Biên tập viên phản biện (Critic) đang soi lỗi logic & nhịp truyện...",
                "\n\n".join(acts),
                notes_output,
                None,
            )
            labeled_draft = "\n\n".join(
                f"### HỒI {i + 1}\n{text}" for i, text in enumerate(acts)
            )
            critic_prompt = PROMPT_CRITIC.format(
                subgenre=subgenre,
                outline=_truncate_text(outline_text, 2500),
                lore_context=_truncate_text(lore_context, 1500),
                labeled_draft=labeled_draft,
            )
            critic_raw = chat_completion(
                critic_prompt, chosen_model, 0.3, SYSTEM_BASE, num_ctx=16384
            )
            critic_json = _extract_json_block(critic_raw)

            if critic_json:
                score = critic_json.get("score", 10)
                issues = critic_json.get("issues", [])
                weakest_act = critic_json.get("weakest_act")
                rewrite_instruction = critic_json.get("rewrite_instruction", "")

                issues_md = "\n".join(f"- {it}" for it in issues) if issues else "- Không có lỗi lớn."
                critic_md = (
                    f"## 3. Báo cáo Phản biện (Critic)\n\n"
                    f"- **Điểm đánh giá:** {score}/10\n"
                    f"- **Hồi yếu nhất:** {weakest_act if weakest_act else 'Không có'}\n"
                    f"- **Vấn đề phát hiện:**\n{issues_md}\n"
                    f"- **Đề xuất chỉnh sửa:** {rewrite_instruction or 'Không cần sửa.'}"
                )

                if (
                    isinstance(score, (int, float))
                    and score < 7
                    and weakest_act in (1, 2, 3, 4)
                    and rewrite_instruction
                ):
                    yield (
                        f"⏳ Critic chấm {score}/10. Đang tự động viết lại Hồi {weakest_act}/4...",
                        "\n\n".join(acts),
                        f"{notes_output}\n\n---\n\n{critic_md}",
                        None,
                    )
                    idx = int(weakest_act) - 1
                    prev_ctx = acts[idx - 1][-1200:] if idx > 0 else "(Mở đầu truyện)"
                    next_ctx = acts[idx + 1][:1200] if idx < 3 else "(Kết thúc truyện)"
                    surrounding = f"Đoạn trước:\n{prev_ctx}\n\nĐoạn sau:\n{next_ctx}"

                    rewrite_prompt = PROMPT_REWRITE_ACT.format(
                        act_num=weakest_act,
                        outline=_truncate_text(outline_text, 2500),
                        lore_context=_truncate_text(lore_context, 1500),
                        style_sample=_truncate_text(style_sample, 1800),
                        original_act=acts[idx],
                        rewrite_instruction=rewrite_instruction,
                        surrounding_context=surrounding,
                    )
                    acts[idx] = chat_completion(
                        rewrite_prompt, chosen_model, temperature, SYSTEM_BASE
                    )
                    _autosave_draft(acts)
                    critic_md += f"\n\n✅ *Đã tự động viết lại Hồi {weakest_act} theo góp ý của Critic.*"

                notes_output = f"{notes_output}\n\n---\n\n{critic_md}"
            else:
                notes_output = (
                    f"{notes_output}\n\n---\n\n## 3. Báo cáo Phản biện (Critic)\n\n{critic_raw}"
                )

        draft_text = "\n\n".join(acts).strip()

        # Bước 4: Biên tập
        if skip_edit:
            final_story = f"# Truyện Ngắn Kinh Dị\n\n{draft_text}"
        else:
            yield (
                "⏳ Bước 4/4: Đang biên tập câu chữ, nhịp điệu và đặt tên truyện...",
                draft_text,
                notes_output,
                None,
            )
            edit_prompt = PROMPT_EDIT.format(draft_text=draft_text)
            final_story = chat_completion(
                edit_prompt,
                chosen_model,
                max(0.3, float(temperature) - 0.15),
                SYSTEM_BASE,
                num_ctx=16384,
            )

        # Bước 5: Xuất đa định dạng
        yield "⏳ Đang xuất truyện ra .md, .docx và .epub...", final_story, notes_output, None
        files = export_story(final_story)
        yield (
            f"🎉 Hoàn tất! Đã xuất 3 định dạng (.md, .docx, .epub) vào thư mục outputs.",
            final_story,
            notes_output,
            files,
        )

    except Exception as exc:
        yield f"❌ Lỗi: {exc}", "", "", None


def start_interactive_story(
    idea: str,
    subgenre: str,
    model_name: str,
    temperature: float,
    selected_lore: Optional[List[str]],
    use_folklore_rag: bool,
) -> Generator[Tuple[str, str, str, Dict[str, Any], Any, Any], None, None]:
    """Pha 1 của Chế độ Tương tác: Viết Hồi 1-3 và sinh 3 lựa chọn A/B/C cho Hồi 4."""
    if not idea or not idea.strip():
        yield (
            "Vui lòng nhập ý tưởng ban đầu.",
            "",
            "",
            {},
            gr.update(choices=[], value=None),
            gr.update(visible=False),
        )
        return

    chosen_model = (model_name or DEFAULT_MODEL).strip()

    try:
        yield (
            "⏳ Đang nạp Văn mẫu, Lorebook & RAG Dân gian...",
            "",
            "",
            {},
            gr.update(choices=[], value=None),
            gr.update(visible=False),
        )
        style_sample, lore_context, folklore_context = _prepare_contexts(
            idea, selected_lore, use_folklore_rag
        )

        # Bước 1: Brainstorm
        yield (
            "⏳ [Tương tác] Bước 1/3: Đang phát triển ý tưởng...",
            "",
            "",
            {},
            gr.update(),
            gr.update(visible=False),
        )
        brainstorm_text = chat_completion(
            PROMPT_BRAINSTORM.format(
                idea=idea.strip(),
                subgenre=subgenre,
                lore_context=lore_context,
                folklore_context=folklore_context,
            ),
            chosen_model,
            temperature,
            SYSTEM_BASE,
        )
        notes_output = f"## 1. Ý tưởng & Cú lật\n\n{brainstorm_text}"

        # Bước 2: Outline
        yield (
            "⏳ [Tương tác] Bước 2/3: Đang lập dàn ý 4 hồi...",
            "",
            notes_output,
            {},
            gr.update(),
            gr.update(visible=False),
        )
        outline_text = chat_completion(
            PROMPT_OUTLINE.format(
                brainstorm_result=brainstorm_text,
                lore_context=lore_context,
                folklore_context=folklore_context,
            ),
            chosen_model,
            temperature,
            SYSTEM_BASE,
        )
        notes_output = f"{notes_output}\n\n---\n\n## 2. Dàn ý 4 hồi\n\n{outline_text}"

        # Bước 3: Viết Hồi 1, 2, 3
        acts: List[str] = []
        for act_num in range(1, 4):
            yield (
                f"⏳ [Tương tác] Bước 3/3: Đang viết Hồi {act_num}/3...",
                "\n\n".join(acts),
                notes_output,
                {},
                gr.update(),
                gr.update(visible=False),
            )
            full_prev = "\n\n".join(acts)
            sliding_prev = (
                full_prev[-2500:]
                if full_prev
                else "(Đây là Hồi 1, chưa có nội dung trước đó.)"
            )
            act_text = chat_completion(
                PROMPT_WRITE_ACT.format(
                    act_num=act_num,
                    outline=_truncate_text(outline_text, 2500),
                    lore_context=_truncate_text(lore_context, 1500),
                    folklore_context=_truncate_text(folklore_context, 1500),
                    style_sample=_truncate_text(style_sample, 1800),
                    previous_text=sliding_prev,
                ),
                chosen_model,
                temperature,
                SYSTEM_BASE,
            )
            acts.append(act_text)
            _autosave_draft(acts)

        acts_1_to_3 = "\n\n".join(acts)
        yield (
            "⏳ Đang tạo 3 ngã rẽ sinh tử cho Hồi 4...",
            acts_1_to_3,
            notes_output,
            {},
            gr.update(),
            gr.update(visible=False),
        )

        choices_raw = chat_completion(
            PROMPT_INTERACTIVE_CHOICES.format(
                outline=_truncate_text(outline_text, 2500),
                acts_1_to_3=acts_1_to_3[-3500:],
            ),
            chosen_model,
            0.7,
            SYSTEM_BASE,
        )
        parsed = _extract_json_block(choices_raw)
        choices = parsed.get("choices", []) if parsed else []
        if not isinstance(choices, list) or len(choices) < 2:
            choices = [
                "A. Đối mặt trực diện với nguồn cơn nỗi sợ ngay tại hiện trường.",
                "B. Tìm cách bỏ chạy khỏi nơi này trước khi trời sáng.",
                "C. Thử thực hiện một nghi thức / hành động liều lĩnh để phá vỡ quy luật.",
            ]

        state = {
            "acts": acts,
            "outline": outline_text,
            "notes_output": notes_output,
            "style_sample": style_sample,
            "lore_context": lore_context,
            "folklore_context": folklore_context,
        }

        yield (
            "⏸️ Đã dừng ở cuối Hồi 3! Hãy chọn 1 lối đi (hoặc tự nhập hành động) ở cột trái để viết tiếp Hồi 4.",
            acts_1_to_3,
            notes_output,
            state,
            gr.update(choices=choices, value=choices[0]),
            gr.update(visible=True),
        )
    except Exception as exc:
        yield (
            f"❌ Lỗi: {exc}",
            "",
            "",
            {},
            gr.update(choices=[], value=None),
            gr.update(visible=False),
        )


def continue_interactive_story(
    state: Dict[str, Any],
    selected_choice: str,
    custom_choice: str,
    model_name: str,
    temperature: float,
    skip_edit: bool,
) -> Generator[Tuple[str, str, str, Optional[List[str]], Any], None, None]:
    """Pha 2 của Chế độ Tương tác: Viết Hồi 4 theo nhánh đã chọn và xuất file."""
    if not state or "acts" not in state:
        yield (
            "Chưa có dữ liệu Hồi 1-3. Hãy chạy Pha 1 trước.",
            "",
            "",
            None,
            gr.update(),
        )
        return

    chosen_model = (model_name or DEFAULT_MODEL).strip()
    user_choice = (custom_choice or "").strip() or (selected_choice or "").strip()
    if not user_choice:
        yield (
            "Vui lòng chọn một phương án hoặc tự nhập hành động.",
            "\n\n".join(state["acts"]),
            state.get("notes_output", ""),
            None,
            gr.update(visible=True),
        )
        return

    try:
        acts = list(state["acts"])
        notes_output = state.get("notes_output", "")
        notes_output += f"\n\n---\n\n## 🔀 Nhánh đã chọn cho Hồi 4\n\n{user_choice}"

        yield (
            "⏳ Đang viết Hồi 4 theo lựa chọn của bạn...",
            "\n\n".join(acts),
            notes_output,
            None,
            gr.update(visible=True),
        )

        act4 = chat_completion(
            PROMPT_WRITE_ACT_4_BRANCH.format(
                user_choice=user_choice,
                outline=_truncate_text(state.get("outline", ""), 2500),
                lore_context=_truncate_text(state.get("lore_context", ""), 1500),
                folklore_context=_truncate_text(state.get("folklore_context", ""), 1500),
                style_sample=_truncate_text(state.get("style_sample", ""), 1800),
                previous_text="\n\n".join(acts)[-2000:],
            ),
            chosen_model,
            temperature,
            SYSTEM_BASE,
        )
        acts.append(act4)
        _autosave_draft(acts)
        draft_text = "\n\n".join(acts).strip()

        if skip_edit:
            final_story = f"# Truyện Ngắn Kinh Dị\n\n{draft_text}"
        else:
            yield (
                "⏳ Đang biên tập toàn bộ truyện và đặt tên...",
                draft_text,
                notes_output,
                None,
                gr.update(visible=True),
            )
            final_story = chat_completion(
                PROMPT_EDIT.format(draft_text=draft_text),
                chosen_model,
                max(0.3, float(temperature) - 0.15),
                SYSTEM_BASE,
                num_ctx=16384,
            )

        yield (
            "⏳ Đang xuất truyện ra .md, .docx và .epub...",
            final_story,
            notes_output,
            None,
            gr.update(visible=False),
        )
        files = export_story(final_story)
        yield (
            "🎉 Hoàn tất truyện tương tác! Đã xuất 3 định dạng (.md, .docx, .epub).",
            final_story,
            notes_output,
            files,
            gr.update(visible=False),
        )
    except Exception as exc:
        yield (
            f"❌ Lỗi: {exc}",
            "\n\n".join(state.get("acts", [])),
            state.get("notes_output", ""),
            None,
            gr.update(visible=True),
        )
