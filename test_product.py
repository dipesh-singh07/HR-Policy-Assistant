import re
import tempfile
import unittest
from unittest.mock import Mock, patch

from streamlit.testing.v1 import AppTest

from demo import EXAMPLES, sample_answer
from ingest import ingest_document, load_policy, open_index, policy_blocks
from rag_pipeline import AssistantUnavailable, Evidence, HRPolicyAssistant, Selection
from settings import DEMO_PDF


class KeywordEmbeddings:
    """Tiny deterministic embedding used only to exercise the real persisted database."""

    def embed_query(self, text):
        words = set(re.findall(r"[a-z]+", text.lower()))
        return [float(word in words) for word in ("annual", "leave", "remote", "work")] + [0.05]

    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]


class ProductTests(unittest.TestCase):
    def setUp(self):
        self.retriever = Mock()
        self.retriever.invoke.return_value = load_policy(DEMO_PDF)
        self.selector = Mock()
        self.assistant = HRPolicyAssistant(retriever=self.retriever, selector=self.selector)

    def test_headings_change_within_page_and_carry_over(self):
        passages = list(policy_blocks([
            "SECTION - I\n[A] Leave\nPrior policy\n[B] Hours\nCurrent policy",
            "Continuation\nSECTION - II\nNew section",
        ]))
        self.assertEqual([(p, h) for p, h, _ in passages], [
            (1, "SECTION - I"), (1, "[A] Leave"), (1, "[B] Hours"),
            (2, "[B] Hours"), (2, "SECTION - II"),
        ])

    def test_pdf_citations_identify_pdf_page_and_section(self):
        answer = sample_answer("How many remote days are allowed?")
        self.assertEqual(answer["sources"][0]["page"], 2)
        self.assertEqual(answer["sources"][0]["section"], "[B] Remote Work Policy")

    def test_persistence_repeat_ingestion_and_relevance(self):
        with tempfile.TemporaryDirectory() as directory:
            embeddings = KeywordEmbeddings()
            first = ingest_document(DEMO_PDF, directory, embeddings=embeddings)
            ids = first.get(include=[])["ids"]
            second = ingest_document(DEMO_PDF, directory, embeddings=embeddings)
            self.assertCountEqual(second.get(include=[])["ids"], ids)
            reopened = open_index(directory, embeddings=embeddings)
            doc = reopened.similarity_search("remote work", k=1)[0]
            self.assertEqual(doc.metadata["page_label"], 2)
            self.assertIn("two days per week", doc.page_content)

    def test_returns_only_the_selected_verbatim_evidence(self):
        docs = self.retriever.invoke.return_value
        index, doc = next((i, d) for i, d in enumerate(docs, 1) if d.metadata["section"] == "[A] Annual Leave")
        quote = "Full-time employees receive 20 days of annual leave each calendar year."
        self.selector.invoke.return_value = Selection(evidence=[Evidence(excerpt_id=index, quote=quote)])
        answer = self.assistant.ask("How much annual leave?")
        self.assertEqual(answer["answer"], quote)
        self.assertEqual(len(answer["sources"]), 1)
        self.assertEqual(answer["sources"][0]["page"], doc.metadata["page_label"])

    def test_unsupported_question(self):
        self.selector.invoke.return_value = Selection(evidence=[])
        answer = self.assistant.ask("What is the health insurance premium?")
        self.assertEqual(answer["answer"], "Not found")
        self.assertFalse(answer["sources"])

    def test_fabricated_quote_and_out_of_range_citation(self):
        for evidence in [Evidence(excerpt_id=1, quote="Invented line"), Evidence(excerpt_id=999, quote="anything")]:
            self.selector.invoke.return_value = Selection(evidence=[evidence])
            with self.assertRaises(AssistantUnavailable):
                self.assistant.ask("How much leave?")

    def test_provider_failure_hides_detail(self):
        self.selector.invoke.side_effect = RuntimeError("private token")
        with self.assertRaises(AssistantUnavailable) as error:
            self.assistant.ask("How much leave?")
        self.assertNotIn("private token", str(error.exception))

    def test_missing_credentials(self):
        with patch.dict("os.environ", {"GEMINI_API_KEY": "", "GOOGLE_API_KEY": ""}):
            with self.assertRaisesRegex(AssistantUnavailable, "GEMINI_API_KEY"):
                HRPolicyAssistant()

    def test_invalid_queries_do_not_trigger_retrieval(self):
        for query in [" ", 123, "x" * 1001]:
            with self.assertRaises(ValueError):
                self.assistant.ask(query)
        self.retriever.invoke.assert_not_called()

    def test_streamlit_demo_and_reset(self):
        app = AppTest.from_file("app.py").run()
        self.assertFalse(app.exception)
        supported, _, unsupported = EXAMPLES
        next(b for b in app.button if b.label == supported).click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Page 1" in item.label for item in app.expander))
        next(b for b in app.button if b.label == unsupported).click().run()
        self.assertEqual(app.warning[0].value, "Not found")
        next(b for b in app.button if b.label == "Reset conversation").click().run()
        self.assertFalse(app.warning)
