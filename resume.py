from pypdf import PdfReader


def read_resume(uploaded_file):
    """Return plain text from a PDF or TXT upload. Empty string if no text layer."""
    if uploaded_file.name.lower().endswith(".pdf"):
        return " ".join(p.extract_text() or "" for p in PdfReader(uploaded_file).pages)
    return uploaded_file.read().decode("utf-8", "ignore")
