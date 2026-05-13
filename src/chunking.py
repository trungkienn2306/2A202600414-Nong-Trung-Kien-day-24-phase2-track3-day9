from __future__ import annotations

import glob
import re
from dataclasses import dataclass, field
from pathlib import Path

from .config import DATA_DIR


@dataclass(frozen=True)
class Chunk:
    text: str
    metadata: dict = field(default_factory=dict)
    parent_id: str | None = None


def load_documents(data_dir: Path = DATA_DIR) -> list[dict]:
    docs = []
    for file_path in sorted(glob.glob(str(data_dir / "*.md"))):
        path = Path(file_path)
        docs.append({"text": path.read_text(encoding="utf-8"), "metadata": {"source": path.name}})
    return docs


def chunk_basic(text: str, chunk_size: int = 900, metadata: dict | None = None) -> list[Chunk]:
    metadata = metadata or {}
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[Chunk] = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) > chunk_size and current:
            chunks.append(Chunk(text=current.strip(), metadata={**metadata, "chunk_index": len(chunks), "strategy": "basic"}))
            current = ""
        current += para + "\n\n"
    if current.strip():
        chunks.append(Chunk(text=current.strip(), metadata={**metadata, "chunk_index": len(chunks), "strategy": "basic"}))
    return chunks


def chunk_hierarchical(text: str, parent_size: int = 2200, child_size: int = 650, metadata: dict | None = None) -> tuple[list[Chunk], list[Chunk]]:
    metadata = metadata or {}
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    parents: list[Chunk] = []
    children: list[Chunk] = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) > parent_size and current:
            parent_id = f"{metadata.get('source', 'doc')}_parent_{len(parents)}"
            parents.append(Chunk(text=current.strip(), metadata={**metadata, "chunk_type": "parent", "parent_id": parent_id}))
            current = ""
        current += para + "\n\n"
    if current.strip():
        parent_id = f"{metadata.get('source', 'doc')}_parent_{len(parents)}"
        parents.append(Chunk(text=current.strip(), metadata={**metadata, "chunk_type": "parent", "parent_id": parent_id}))
    for parent in parents:
        start = 0
        while start < len(parent.text):
            end = min(start + child_size, len(parent.text))
            boundary = parent.text.rfind(" ", start, end)
            if boundary <= start or end == len(parent.text):
                boundary = end
            child_text = parent.text[start:boundary].strip()
            if child_text:
                children.append(Chunk(text=child_text, metadata={**metadata, "chunk_type": "child", "chunk_index": len(children)}, parent_id=parent.metadata["parent_id"]))
            start = max(boundary, start + 1)
    return parents, children


def chunk_structure_aware(text: str, metadata: dict | None = None) -> list[Chunk]:
    metadata = metadata or {}
    sections = re.split(r"(^#{1,4}\s+.+$)", text, flags=re.MULTILINE)
    chunks: list[Chunk] = []
    header = ""
    content = ""
    for part in sections:
        if re.match(r"^#{1,4}\s+", part):
            if content.strip():
                chunks.append(Chunk(text=f"{header}\n{content}".strip(), metadata={**metadata, "section": header.strip(), "strategy": "structure", "chunk_index": len(chunks)}))
            header = part.strip()
            content = ""
        else:
            content += part
    if content.strip():
        chunks.append(Chunk(text=f"{header}\n{content}".strip(), metadata={**metadata, "section": header.strip(), "strategy": "structure", "chunk_index": len(chunks)}))
    return chunks


def build_child_chunks() -> list[dict]:
    chunks: list[dict] = []
    for doc in load_documents():
        _, children = chunk_hierarchical(doc["text"], metadata=doc["metadata"])
        chunks.extend({"text": child.text, "metadata": {**child.metadata, "parent_id": child.parent_id}} for child in children)
    return chunks
