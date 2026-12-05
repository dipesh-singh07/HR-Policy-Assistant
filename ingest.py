"""Extract page-local policy passages and persist a versioned Chroma index."""

import argparse
import hashlib
import re
from pathlib import Path

from chromadb.config import Settings
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from settings import DEMO_PDF, configured_path

COLLECTION = "policy_minilm_v2"
SECTION = re.compile(r"^SECTION\s*[-–]\s*[IVX]+\b", re.I)
HEADING = re.compile(r"^(?:\[[A-Z]\]\s*\S|Annexure\s+[IVX]+\b)", re.I)


class LocalChromaEmbeddings:
    """Use the same MiniLM embeddings for indexing and querying."""

    def __init__(self):
        self.fn = ONNXMiniLM_L6_V2(preferred_providers=["CPUExecutionProvider"])

    def embed_documents(self, texts):
        return self.fn(texts)

    def embed_query(self, text):
        return self.fn([text])[0]


def policy_blocks(pages):
    section, policy = "General", ""
    for page_number, text in enumerate(pages, start=1):
        lines = []
        for raw in text.splitlines():
            line = raw.strip()
            is_section = SECTION.match(line)
            is_heading = HEADING.match(line)
            if is_section or is_heading:
                if lines:
                    yield page_number, policy or section, "\n".join(lines)
                    lines = []
                if is_section:
                    section, policy = line, ""
                else:
                    policy = line
            if line:
                lines.append(line)
        if lines:
            yield page_number, policy or section, "\n".join(lines)


def extract_section_headers(pages_text):
    """Return the final section on each page for the legacy audit script."""
    headers = ["General"] * len(pages_text)
    for page, section, _ in policy_blocks(pages_text):
        headers[page - 1] = section
    return headers


def load_policy(pdf_path):
    pdf_path = Path(pdf_path)
    reader = PdfReader(pdf_path)
    passages = [
        Document(page_content=text, metadata={"source": pdf_path.name, "page": page - 1,
                 "page_label": page, "section": section})
        for page, section, text in policy_blocks(p.extract_text() or "" for p in reader.pages)
    ]
    if not passages:
        raise ValueError("The PDF contains no extractable text. Use a text-based PDF.")
    return passages


def open_index(persist_dir, *, embeddings=None):
    return Chroma(
        collection_name=COLLECTION, persist_directory=str(persist_dir),
        client_settings=Settings(anonymized_telemetry=False, is_persistent=True),
        embedding_function=embeddings if embeddings is not None else LocalChromaEmbeddings(),
        collection_metadata={"hnsw:space": "cosine"},
    )


def ingest_document(pdf_path=None, persist_dir=None, force_local=False, *, embeddings=None):
    """Upsert stable IDs, then remove chunks superseded by the current PDF.

    Run ingestion as a single maintenance process while the application is stopped.
    The retained force_local argument supports the original CLI and callers.
    """
    pdf_path = pdf_path or configured_path("PDF_PATH", DEMO_PDF)
    persist_dir = persist_dir or configured_path("CHROMA_DB_DIR", "db")
    splitter = RecursiveCharacterTextSplitter(chunk_size=850, chunk_overlap=120)
    chunks = splitter.split_documents(load_policy(pdf_path))
    ids = [
        hashlib.sha256(repr((index, chunk.metadata, chunk.page_content)).encode()).hexdigest()
        for index, chunk in enumerate(chunks)
    ]
    store = open_index(persist_dir, embeddings=embeddings)
    previous = set(store.get(include=[])["ids"])
    incoming = [(chunk, key) for chunk, key in zip(chunks, ids) if key not in previous]
    if incoming:
        documents, new_ids = zip(*incoming)
        for start in range(0, len(new_ids), 128):
            store.add_documents(list(documents[start:start + 128]), ids=list(new_ids[start:start + 128]))
    stale = previous.difference(ids)
    if stale:
        store.delete(ids=sorted(stale))
    return store


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", nargs="?")
    parser.add_argument("--local", action="store_true", help="Use local embeddings (the default)")
    args = parser.parse_args()
    store = ingest_document(args.pdf, force_local=args.local)
    print(f"Indexed {len(store.get(include=[])[ 'ids' ])} passages.")
