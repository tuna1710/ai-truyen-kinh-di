import json
import os
import re
import uuid
from typing import Dict, List, Optional, Tuple

import numpy as np

from llm_client import get_embedding


def get_data_dir() -> str:
    return os.getenv("STORY_DATA_DIR", "./data")


def ensure_data_dirs() -> Dict[str, str]:
    base = get_data_dir()
    subdirs = {
        "base": base,
        "style_samples": os.path.join(base, "style_samples"),
        "lorebook": os.path.join(base, "lorebook"),
        "folklore": os.path.join(base, "folklore"),
        "folklore_index": os.path.join(base, "folklore_index"),
        "datasets": os.path.join(base, "datasets"),
        "models_gguf": os.path.join(base, "models_gguf"),
        "outputs": os.path.join(base, "outputs"),
    }
    for path in subdirs.values():
        os.makedirs(path, exist_ok=True)
    return subdirs


# Ensure directories exist on import
ensure_data_dirs()


# ==========================================
# 1. STYLE SAMPLES
# ==========================================
def load_style_samples(max_chars: int = 2500) -> str:
    """Đọc các file văn mẫu (.txt, .md) trong ./data/style_samples/."""
    dirs = ensure_data_dirs()
    samples_dir = dirs["style_samples"]
    samples = []
    total_len = 0

    for fname in sorted(os.listdir(samples_dir)):
        if not fname.lower().endswith((".txt", ".md")):
            continue
        fpath = os.path.join(samples_dir, fname)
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


# ==========================================
# 2. LOREBOOK MANAGER
# ==========================================
def _slugify(text: str) -> str:
    cleaned = re.sub(r"[^\w\s-]", "", text.strip(), flags=re.UNICODE)
    cleaned = re.sub(r"[\s]+", "_", cleaned).strip("_").lower()
    return cleaned[:40] or uuid.uuid4().hex[:8]


def list_lore_entries() -> List[Dict[str, str]]:
    """Trả về danh sách tất cả mục Lorebook trong ./data/lorebook/."""
    dirs = ensure_data_dirs()
    lore_dir = dirs["lorebook"]
    entries = []
    for fname in sorted(os.listdir(lore_dir)):
        if not fname.lower().endswith(".json"):
            continue
        fpath = os.path.join(lore_dir, fname)
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and "name" in data:
                entries.append(data)
        except Exception:
            continue
    return entries


def save_lore_entry(
    name: str,
    category: str,
    description: str,
    traits_or_rules: str,
    entry_id: Optional[str] = None,
) -> Dict[str, str]:
    """Lưu hoặc cập nhật 1 mục Lorebook thành file .json."""
    if not name or not name.strip():
        raise ValueError("Tên thực thể Lorebook không được để trống.")

    dirs = ensure_data_dirs()
    lore_dir = dirs["lore_book"] if "lore_book" in dirs else dirs["lorebook"]

    clean_id = (entry_id or "").strip() or _slugify(name)
    entry = {
        "id": clean_id,
        "name": name.strip(),
        "category": (category or "Nhân vật").strip(),
        "description": (description or "").strip(),
        "traits_or_rules": (traits_or_rules or "").strip(),
    }

    fpath = os.path.join(lore_dir, f"{clean_id}.json")
    with open(fpath, "w", encoding="utf-8") as f:
        json.dump(entry, f, ensure_ascii=False, indent=2)

    return entry


def delete_lore_entry(entry_id_or_name: str) -> bool:
    """Xóa mục Lorebook theo id hoặc name."""
    if not entry_id_or_name or not entry_id_or_name.strip():
        return False
    target = entry_id_or_name.strip()
    dirs = ensure_data_dirs()
    lore_dir = dirs["lorebook"]

    for fname in os.listdir(lore_dir):
        if not fname.lower().endswith(".json"):
            continue
        fpath = os.path.join(lore_dir, fname)
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("id") == target or data.get("name") == target:
                os.remove(fpath)
                return True
        except Exception:
            continue
    return False


def build_lore_context(selected_names: Optional[List[str]]) -> str:
    """Tổng hợp nội dung Lorebook được chọn thành đoạn văn bản ngữ cảnh."""
    if not selected_names:
        return "(Không chọn thực thể Lorebook cố định nào.)"

    entries = list_lore_entries()
    selected_set = set(selected_names)
    blocks = []
    for item in entries:
        if item.get("name") in selected_set or item.get("id") in selected_set:
            blocks.append(
                f"- [{item.get('category', 'Khác')}] **{item.get('name')}**: "
                f"{item.get('description', '')} | "
                f"Đặc điểm / Quy tắc: {item.get('traits_or_rules', '')}"
            )

    if not blocks:
        return "(Không chọn thực thể Lorebook cố định nào.)"
    return "\n".join(blocks)


# ==========================================
# 3. FOLKLORE RAG ENGINE
# ==========================================
def list_folklore_files() -> List[str]:
    """Liệt kê các file .txt/.md trong ./data/folklore/."""
    dirs = ensure_data_dirs()
    folklore_dir = dirs["folklore"]
    return [
        f
        for f in sorted(os.listdir(folklore_dir))
        if f.lower().endswith((".txt", ".md"))
        and os.path.isfile(os.path.join(folklore_dir, f))
    ]


def save_folklore_file(filename: str, content: str) -> str:
    """Lưu nội dung tư liệu dân gian vào ./data/folklore/."""
    dirs = ensure_data_dirs()
    clean_name = os.path.basename(filename.strip())
    if not clean_name.lower().endswith((".txt", ".md")):
        clean_name += ".md"
    fpath = os.path.join(dirs["folklore"], clean_name)
    with open(fpath, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    return fpath


def _chunk_text(text: str, chunk_size: int = 600, overlap: int = 100) -> List[str]:
    """Cắt văn bản thành các đoạn ~500-700 ký tự có overlap ~100 ký tự."""
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start += step
    return chunks


def _get_folklore_signature() -> List[Tuple[str, float]]:
    dirs = ensure_data_dirs()
    folklore_dir = dirs["folklore"]
    sig = []
    for fname in list_folklore_files():
        fpath = os.path.join(folklore_dir, fname)
        sig.append((fname, os.path.getmtime(fpath)))
    return sig


def index_folklore(force: bool = False, embed_model: str = "bge-m3") -> str:
    """Lập chỉ mục RAG cho kho tư liệu dân gian và lưu cache vào ./data/folklore_index/."""
    dirs = ensure_data_dirs()
    folklore_dir = dirs["folklore"]
    index_dir = dirs["folklore_index"]

    chunks_path = os.path.join(index_dir, "chunks.json")
    vectors_path = os.path.join(index_dir, "index.npz")
    meta_path = os.path.join(index_dir, "meta.json")

    current_sig = _get_folklore_signature()
    if not current_sig:
        return "Thư mục ./data/folklore/ đang trống. Hãy thêm file .txt hoặc .md trước khi đánh chỉ mục."

    if not force and os.path.exists(meta_path) and os.path.exists(chunks_path):
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                old_meta = json.load(f)
            if old_meta.get("signature") == [list(x) for x in current_sig]:
                return f"Chỉ mục RAG đã cập nhật sẵn ({old_meta.get('num_chunks', 0)} đoạn)."
        except Exception:
            pass

    all_chunks: List[Dict[str, str]] = []
    for fname, _ in current_sig:
        fpath = os.path.join(folklore_dir, fname)
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                content = f.read()
            for idx, piece in enumerate(_chunk_text(content)):
                all_chunks.append({"source": fname, "chunk_id": str(idx), "text": piece})
        except OSError:
            continue

    with open(chunks_path, "w", encoding="utf-8") as f:
        json.dump(all_chunks, f, ensure_ascii=False, indent=2)

    vectors = []
    embed_ok = True
    for item in all_chunks:
        vec = get_embedding(item["text"], embed_model=embed_model)
        if vec is None:
            embed_ok = False
            break
        vectors.append(vec)

    if embed_ok and vectors:
        mat = np.array(vectors, dtype=np.float32)
        np.savez_compressed(vectors_path, embeddings=mat)
        mode = f"vector ({embed_model})"
    else:
        if os.path.exists(vectors_path):
            os.remove(vectors_path)
        mode = "từ khóa (fallback do chưa có model bge-m3 hoặc Ollama chưa bật)"

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "signature": [list(x) for x in current_sig],
                "num_chunks": len(all_chunks),
                "mode": mode,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    return f"✅ Đã lập chỉ mục {len(all_chunks)} đoạn tư liệu bằng chế độ {mode}."


def _keyword_fallback_search(
    query: str, chunks: List[Dict[str, str]], top_k: int = 3
) -> List[Dict[str, str]]:
    words = [w.lower() for w in re.findall(r"\w+", query, flags=re.UNICODE) if len(w) > 1]
    if not words:
        return chunks[:top_k]

    scored = []
    for item in chunks:
        text_lower = item["text"].lower()
        score = sum(text_lower.count(w) for w in words)
        scored.append((score, item))

    scored.sort(key=lambda x: x[0], reverse=True)
    results = [item for score, item in scored[:top_k] if score > 0]
    return results if results else chunks[:top_k]


def retrieve_folklore(query: str, top_k: int = 3, embed_model: str = "bge-m3") -> str:
    """Truy xuất top-k đoạn tư liệu dân gian liên quan nhất."""
    if not list_folklore_files():
        return ""

    dirs = ensure_data_dirs()
    index_dir = dirs["folklore_index"]
    chunks_path = os.path.join(index_dir, "chunks.json")
    vectors_path = os.path.join(index_dir, "index.npz")
    meta_path = os.path.join(index_dir, "meta.json")

    # Tự động cập nhật index nếu file thay đổi hoặc chưa có index
    need_reindex = not os.path.exists(chunks_path) or not os.path.exists(meta_path)
    if not need_reindex:
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                old_meta = json.load(f)
            if old_meta.get("signature") != [list(x) for x in _get_folklore_signature()]:
                need_reindex = True
        except Exception:
            need_reindex = True

    if need_reindex:
        index_folklore(force=True, embed_model=embed_model)

    if not os.path.exists(chunks_path):
        return ""

    with open(chunks_path, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    if not chunks:
        return ""

    selected_chunks: List[Dict[str, str]] = []
    if os.path.exists(vectors_path):
        query_vec = get_embedding(query, embed_model=embed_model)
        if query_vec is not None:
            try:
                data = np.load(vectors_path)
                mat = data["embeddings"]
                q = np.array(query_vec, dtype=np.float32)
                q_norm = np.linalg.norm(q) + 1e-10
                m_norms = np.linalg.norm(mat, axis=1) + 1e-10
                sims = np.dot(mat, q) / (m_norms * q_norm)
                top_indices = np.argsort(sims)[::-1][:top_k]
                selected_chunks = [chunks[int(i)] for i in top_indices]
            except Exception:
                selected_chunks = []

    if not selected_chunks:
        selected_chunks = _keyword_fallback_search(query, chunks, top_k=top_k)

    formatted = [
        f"[Nguồn: {c['source']}]\n{c['text']}" for c in selected_chunks
    ]
    return "\n\n---\n\n".join(formatted)
