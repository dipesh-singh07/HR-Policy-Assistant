"""Guided, offline examples sourced from the fictional PDF."""

from ingest import load_policy
from rag_pipeline import result_for, source_for
from settings import DEMO_PDF

EXAMPLES = {
    "How much annual leave do employees get?": ("[A] Annual Leave", "Full-time employees receive"),
    "How many remote days are allowed?": ("[B] Remote Work Policy", "Eligible employees may work remotely"),
    "How much is the health insurance premium?": None,
}


def sample_answer(question):
    target = EXAMPLES[question]
    if target is None:
        return result_for(question, [])
    section, prefix = target
    for doc in load_policy(DEMO_PDF):
        if doc.metadata["section"] == section:
            for line in doc.page_content.splitlines():
                if line.startswith(prefix):
                    return result_for(question, [source_for(doc, line)])
    raise ValueError("The demo PDF is missing the expected excerpt.")
