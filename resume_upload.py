from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from defusedxml.ElementTree import fromstring
from pypdf import PdfReader


MAX_BYTES = 5 * 1024 * 1024
WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def extract_resume(upload):
    extension = Path(upload.filename).suffix.lower()
    if extension not in {".pdf", ".docx", ".txt"}:
        raise ValueError("Choose a PDF, DOCX, or UTF-8 text file.")
    raw = upload.stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Choose a file smaller than or equal to 5 MB.")
    try:
        if extension == ".pdf":
            reader = PdfReader(BytesIO(raw))
            if reader.is_encrypted or len(reader.pages) > 30:
                raise ValueError
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        elif extension == ".docx":
            with ZipFile(BytesIO(raw)) as archive:
                part = archive.getinfo("word/document.xml")
                if part.file_size > 8 * 1024 * 1024:
                    raise ValueError
                root = fromstring(archive.read(part))
            text = "\n".join(
                "".join(node.text or "" for node in paragraph.iter(WORD_NS + "t"))
                for paragraph in root.iter(WORD_NS + "p")
            )
        else:
            text = raw.decode("utf-8-sig")
            if "\x00" in text:
                raise ValueError
    except Exception as error:
        raise ValueError("Could not read this file. Use an unlocked PDF of up to 30 pages, a DOCX, or UTF-8 text.") from error
    if not text.strip():
        raise ValueError("No readable text found. For a scanned resume, use a PDF with selectable text or paste the text below.")
    return text.strip()
