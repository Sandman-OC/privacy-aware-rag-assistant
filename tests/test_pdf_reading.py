from importlib.util import find_spec
from pathlib import Path
import unittest

from rag_assistant.core import read_documents

DATA_DIR = Path(__file__).resolve().parent / "data"


# The documented offline check runs on the standard library alone, without pypdf.
@unittest.skipUnless(find_spec("pypdf"), "pypdf is not installed")
class PdfReadingTests(unittest.TestCase):
    """PDF text extraction keeps working on the pypdf versions in requirements.txt."""

    def test_pdf_text_keeps_its_page_numbers(self):
        # The PDF's second page is blank. Its text uses an embedded font, so reading
        # it relies on the character map stored in the file.
        pages = [(name, page, text.split("\n")[0], " ".join(text.split()))
                 for name, page, text in read_documents(DATA_DIR)]
        self.assertEqual(pages, [
            ("fictional-library-policy.pdf", 1, "Fictional library policy",
             "Fictional library policy All details are invented for software testing. "
             "A learner can borrow six demo books for twenty-one days."),
            ("fictional-library-policy.pdf", 3, "Renewals",
             "Renewals A learner can renew each demo loan twice through the fictional library desk."),
        ])


if __name__ == "__main__":
    unittest.main()
