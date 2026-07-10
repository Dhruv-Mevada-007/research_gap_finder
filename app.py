"""
Research Paper Analyzer
------------------------
Upload a research paper PDF -> extract text/sections -> send to Mistral AI
-> get a detailed breakdown (summary, research gap, contributions, limitations,
future work, etc.) -> display it.

Run with:
    streamlit run app.py
"""

import re
import json
import requests
import streamlit as st
import pdfplumber

# ----------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------

MISTRAL_API_URL = "https://api.mistral.ai/v1/chat/completions"

# Common section headers found in academic papers. Used to auto-split
# the extracted text into sections for nicer display / better prompting.
SECTION_HEADERS = [
    "abstract",
    "introduction",
    "related work",
    "literature review",
    "background",
    "methodology",
    "method",
    "materials and methods",
    "proposed method",
    "experiments",
    "experimental setup",
    "results",
    "results and discussion",
    "discussion",
    "evaluation",
    "conclusion",
    "conclusions",
    "future work",
    "limitations",
    "acknowledgements",
    "acknowledgments",
    "references",
]

# Roughly how many characters of paper text we'll send to the model.
# (Keeps us well within context limits even for long papers.)
MAX_CHARS_TO_SEND = 45000


# ----------------------------------------------------------------------
# PDF EXTRACTION
# ----------------------------------------------------------------------

def extract_text(pdf_file) -> str:
    """Extract raw text from every page of the PDF."""
    full_text = []
    with pdfplumber.open(pdf_file) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            full_text.append(page_text)
    return "\n".join(full_text)


def split_into_sections(text: str) -> dict:
    """
    Naive but effective section splitter: scans lines, and whenever a line
    (stripped, lowercased, punctuation removed) matches a known academic
    section header, starts a new section there.
    """
    lines = text.split("\n")
    sections = {}
    current_title = "Preamble"
    current_lines = []

    def normalize(line: str) -> str:
        cleaned = re.sub(r"^[\d.\s]+", "", line)  # strip leading numbering like "2. "
        cleaned = re.sub(r"[^a-zA-Z ]", "", cleaned).strip().lower()
        return cleaned

    for line in lines:
        norm = normalize(line)
        if norm in SECTION_HEADERS and len(line.strip()) < 60:
            # Save previous section
            if current_lines:
                sections[current_title] = "\n".join(current_lines).strip()
            current_title = line.strip().title()
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines:
        sections[current_title] = "\n".join(current_lines).strip()

    # Drop empty sections
    sections = {k: v for k, v in sections.items() if v.strip()}
    return sections


# ----------------------------------------------------------------------
# MISTRAL API CALL
# ----------------------------------------------------------------------

ANALYSIS_PROMPT_TEMPLATE = """You are an expert research analyst helping a reader quickly understand an academic paper.

Below is the extracted text of a research paper (it may include some noise from PDF extraction like broken line breaks or repeated headers/footers -- ignore that noise).

Analyze the paper and respond in the following structured Markdown format, being specific and detailed (use actual details from the paper, not generic statements):

## 1. Paper Summary
A clear, concise summary of what this paper is about (3-6 sentences).

## 2. Problem Statement
What problem is the paper trying to solve?

## 3. Research Gap
What gap in existing research/literature does this paper identify or address? Be specific about what was missing before this work.

## 4. Methodology
Briefly describe the approach/method/model used.

## 5. Key Contributions
Bullet list of the paper's main contributions.

## 6. Results / Findings
What were the key results? Include specific numbers/metrics if present in the text.

## 7. Limitations
What limitations does the paper mention (or that you can infer)?

## 8. Future Work
What future research directions are suggested (by the authors or that you can infer)?

## 9. Who Should Read This
What kind of researcher/practitioner would find this paper most useful, and why?

If any section's information is not present in the text, say "Not explicitly discussed in the extracted text" rather than making something up.

---
PAPER TEXT:
{paper_text}
---
"""


def call_mistral(api_key: str, paper_text: str, model: str = "mistral-large-latest") -> str:
    """Send the paper text to Mistral's chat completions endpoint and return the analysis."""
    prompt = ANALYSIS_PROMPT_TEMPLATE.format(paper_text=paper_text[:MAX_CHARS_TO_SEND])

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
    }

    response = requests.post(MISTRAL_API_URL, headers=headers, data=json.dumps(payload), timeout=120)

    if response.status_code != 200:
        raise RuntimeError(f"Mistral API error ({response.status_code}): {response.text}")

    data = response.json()
    return data["choices"][0]["message"]["content"]


# ----------------------------------------------------------------------
# STREAMLIT UI
# ----------------------------------------------------------------------

def main():
    st.set_page_config(page_title="Research Paper Analyzer", page_icon="📄", layout="wide")

    st.title("📄 Research Paper Analyzer")
    st.caption("Upload a research paper PDF and get a detailed breakdown: summary, research gap, methodology, limitations, and more — powered by Mistral AI.")

    # --- Sidebar: API key & settings ---
    with st.sidebar:
        st.header("⚙️ Settings")
        api_key = st.text_input("Mistral API Key", type="password", help="Get your key from https://console.mistral.ai/")
        model = st.selectbox(
            "Model",
            ["mistral-large-latest", "mistral-medium-latest", "mistral-small-latest"],
            index=0,
        )
        st.markdown("---")
        st.markdown(
            "**Note:** Your API key is only used for this session and is never stored or logged."
        )

    # --- File upload ---
    uploaded_file = st.file_uploader("Upload a research paper (PDF)", type=["pdf"])

    if uploaded_file is not None:
        with st.spinner("Extracting text from PDF..."):
            raw_text = extract_text(uploaded_file)
            sections = split_into_sections(raw_text)

        if not raw_text.strip():
            st.error("Couldn't extract any text from this PDF. It may be a scanned/image-only PDF that needs OCR.")
            return

        st.success(f"Extracted {len(raw_text):,} characters across {len(sections)} detected sections.")

        with st.expander("📑 View extracted sections"):
            for title, content in sections.items():
                st.markdown(f"**{title}**")
                st.text(content[:1000] + ("..." if len(content) > 1000 else ""))
                st.markdown("---")

        analyze_clicked = st.button("🔍 Analyze Paper", type="primary", use_container_width=True)

        if analyze_clicked:
            if not api_key:
                st.warning("Please enter your Mistral API key in the sidebar first.")
                return

            with st.spinner("Sending to Mistral AI for analysis... this can take 20-60 seconds."):
                try:
                    analysis = call_mistral(api_key, raw_text, model=model)
                except Exception as e:
                    st.error(f"Something went wrong calling the Mistral API:\n\n{e}")
                    return

            st.markdown("## 🧠 Analysis")
            st.markdown(analysis)

            st.download_button(
                "⬇️ Download analysis as Markdown",
                data=analysis,
                file_name=f"{uploaded_file.name.rsplit('.', 1)[0]}_analysis.md",
                mime="text/markdown",
            )
    else:
        st.info("👆 Upload a PDF to get started.")


if __name__ == "__main__":
    main()
