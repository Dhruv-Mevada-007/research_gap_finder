# Research Paper Analyzer

Upload a research paper PDF, and get a detailed AI-generated breakdown of it:
paper summary, problem statement, **research gap**, methodology, key
contributions, results, limitations, future work, and who should read it.

Built with **Python + Streamlit** for the UI, **pdfplumber** for PDF text
extraction, and the **Mistral AI API** for the analysis.

## 1. Setup

```bash
cd research_paper_analyzer
pip install -r requirements.txt
```

## 2. Run

```bash
streamlit run app.py
```

This opens the app in your browser (usually at `http://localhost:8501`).

## 3. Add your Mistral API key

You don't need to edit any code. When the app is running:

1. Get a key from https://console.mistral.ai/ (free tier available).
2. Paste it into the **"Mistral API Key"** field in the left sidebar.
3. Upload a PDF and click **Analyze Paper**.

The key is only used in-memory for that session — it isn't saved to disk or logged.

> If you'd rather not paste it every time, you can hardcode a default in
> `app.py` by changing:
> ```python
> api_key = st.text_input("Mistral API Key", type="password", ...)
> ```
> to:
> ```python
> api_key = st.text_input("Mistral API Key", type="password", value="YOUR_KEY_HERE", ...)
> ```
> (Not recommended if you're going to share this code/repo publicly.)

## How it works

1. **Extraction** (`extract_text`) — pulls raw text from every page of the PDF using `pdfplumber`.
2. **Section detection** (`split_into_sections`) — scans the text for common academic headings (Abstract, Introduction, Methodology, Results, Conclusion, References, etc.) and splits the paper into those sections for preview.
3. **Prompting** (`ANALYSIS_PROMPT_TEMPLATE`) — the extracted text is inserted into a structured prompt that asks the model to return a fixed set of sections (Summary, Research Gap, Methodology, Contributions, Results, Limitations, Future Work, etc.) as Markdown.
4. **API call** (`call_mistral`) — sends the prompt to Mistral's `/v1/chat/completions` endpoint and returns the model's Markdown response.
5. **Display** — the extracted sections are shown in a collapsible preview, and the AI analysis is rendered as Markdown, with a button to download it as a `.md` file.

## Notes / things you may want to extend later

- **Long papers**: only the first ~45,000 characters of extracted text are sent to the model (`MAX_CHARS_TO_SEND` in `app.py`) to stay safely within context limits. For very long papers (30+ pages) you could instead chunk the text and do a map-reduce style summary, or switch to a larger-context Mistral model.
- **Scanned PDFs**: if a PDF is a scanned image with no embedded text layer, `pdfplumber` won't find text. You'd need OCR (e.g. `pytesseract`) as a fallback.
- **Model choice**: `mistral-large-latest` gives the best analysis quality; `mistral-small-latest` is faster/cheaper if you're processing many papers.
- **Batch mode**: currently one PDF at a time. Could be extended to accept multiple PDFs and produce a comparison table (e.g. comparing research gaps across papers).


rjLRTc5J7HB1UBfbQTlgyxGxb61cUOv4