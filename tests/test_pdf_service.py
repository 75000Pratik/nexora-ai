from app.services import pdf_service


def test_extract_text_from_pdf_joins_and_strips_page_text(
    monkeypatch,
    tmp_path,
):
    class FakePage:
        def __init__(self, text):
            self.text = text

        def extract_text(self):
            return self.text

    class FakeReader:
        def __init__(self, file_path):
            self.pages = [
                FakePage(" First page "),
                FakePage(" Second page "),
            ]

    monkeypatch.setattr(pdf_service, "PdfReader", FakeReader)

    result = pdf_service.extract_text_from_pdf(tmp_path / "sample.pdf")

    assert result == "First page \n Second page"