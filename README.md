# HR Policy Assistant

Ask a question about an HR policy PDF and see the passage behind the answer, including the PDF page and section. The guided demo uses a two-page fictional policy from Northwind Studio and runs without an API key.

## Try it

| Mode | What you can do | Requirements |
| --- | --- | --- |
| Guided demo | Try two cited answers and an example that returns **Not found**. Open the PDF to verify the source. | Python and the project dependencies |
| Ask the indexed policy | Ask a free-form question about a PDF you have permission to process. | An indexed PDF and a Gemini API key |

Example from the guided demo:

> **How many remote days are allowed?**
> Eligible employees may work remotely up to two days per week.
> Source: `sample_policy.pdf`, PDF page 2, `[B] Remote Work Policy`.

The sample policy has no health insurance premium, so the corresponding example returns **Not found**.

![Guided demo with an expanded page citation](screenshots/guided-demo.jpg)

[See the Not found state](screenshots/unsupported.jpg).

## Run locally

Use Python 3.12.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

For live questions, copy `.env.example` to `.env` and set `GEMINI_API_KEY` locally. `MODEL_NAME` selects an available Gemini model. By default, the index is written to `db/` and the sample policy is used. To index an authorized text-based PDF, place it in the ignored `data/private/` directory and set `PDF_PATH` accordingly before running ingestion.

```sh
python ingest.py
python ask.py "How much annual leave do employees get?"
streamlit run app.py
```

Choose **Ask the indexed policy** in the sidebar. Initial ingestion downloads the local MiniLM embedding model. Live questions send the question and retrieved excerpts to Gemini. Process only material authorized for that use.

## How it works

```mermaid
flowchart LR
    PDF[Text-based PDF] --> Parse[Extract page and section]
    Parse --> Chunk[Split into page-local passages]
    Chunk --> Index[(ChromaDB with MiniLM)]
    Question --> Index
    Index --> Gemini[Select verbatim evidence]
    Gemini --> Check[Verify quotes against passages]
    Check --> Answer[Show evidence and citations]
```

ChromaDB stores passages and document metadata. Gemini identifies evidence by excerpt ID and returns exact quotes. The server checks that each quote appears in the specified passage and attaches metadata from the index. Empty evidence returns **Not found**. Service and validation errors appear separately.

## Test

```sh
ANONYMIZED_TELEMETRY=False python -m unittest discover -v
```

Offline tests cover PDF extraction, citation validation, repeat ingestion, retrieval with deterministic test embeddings, provider failures, and the Streamlit demo. See [deployment](docs/deployment.md) for hosting and [architecture](docs/architecture.md) for maintenance and limitations.

## Known limitations

- Exact-quote validation proves that the words appear in the specified PDF passage. Gemini can still select an irrelevant or incomplete passage.
- PDF extraction is text-based. Scanned documents need OCR, and complex table layouts may require manual inspection.
- Chat history is for reference. Each question is retrieved independently.
- The fictional demo runs offline with prepared examples. Free-form questions use live Gemini.
- The original coursework PDFs and screenshots predate this update. Redistribution permission for the original manual is unverified. Use the fictional sample for hosted demos.
