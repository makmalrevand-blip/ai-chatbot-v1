from pypdf import PdfReader

document_text = ""

def load_pdf(file):
    global document_text
    reader = PdfReader(file)
    pages = [page.extract_text() for page in reader.pages]
    document_text = "\n".join(pages)
    return len(reader.pages)
