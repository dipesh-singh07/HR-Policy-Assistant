# Architecture and maintenance

## Components

| File | Responsibility |
| --- | --- |
| `ingest.py` | pypdf extraction, section detection, page-local chunking, and ChromaDB ingestion |
| `rag_pipeline.py` | Retrieval, Gemini JSON evidence selection, and quote validation |
| `demo.py` | Local examples from the fictional sample PDF |
| `app.py` / `ask.py` | Streamlit and CLI entry points |
| `settings.py` | Shared model, paths, and credentials configuration |

The PDF's one-based viewer page is the citation coordinate. Printed page labels can differ. A section carries forward across pages until another recognized heading is encountered. Chunk IDs are deterministic for a PDF and chunk configuration. Re-ingesting the same file keeps IDs stable. When replacing a PDF, ingestion adds new passages before deleting superseded IDs. Run it with the application stopped and use one writer per index. Restart the app to reload the index. Existing installations must rerun ingestion for the versioned MiniLM collection.

Each excerpt is untrusted input. The server verifies requested excerpt IDs and normalized quote text. It rejects malformed responses as service errors. The validator does not determine whether the chosen passage answers the question completely. Validation can be strengthened through a representative corpus and a labeled retrieval and answer evaluation set. No accuracy benchmark has been established.

## Dependencies

Python 3.12 is the verified runtime. Streamlit serves the UI, pypdf extracts pages, LangChain provides document splitting and the Chroma integration, and the Google Gen AI SDK requests JSON output. The embedding model runs locally. Only the live-answer path calls Gemini. The Chroma/PostHog combination is constrained for compatibility with the existing database stack. Secret configuration is read from local environment variables or an ignored `.env`.

## Document permissions

The public app should use only the bundled fictional sample. The original commit history contains a third-party policy manual and coursework artifacts. No permission to redistribute that manual was identified in the repository. Keep private documents in ignored local storage and obtain authorization before placing documents or excerpts on a host or sending them to a model provider.
