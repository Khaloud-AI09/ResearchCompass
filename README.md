# ResearchCompass
An AI-powered literature review assistant that synthesizes academic papers into structured summaries, common themes, research gaps, and ELI15 breakdowns using Groq &amp; Llama 3.3 70B.

# Research Compass

> **Navigate dense academic research effortlessly with AI-driven cross-paper synthesis.**

**Research Compass** is an intelligent literature review assistant built for students, researchers, and academics. Reading through multiple 20-page research papers, tracking overlapping methodologies, and identifying unaddressed research gaps is time-consuming. Research Compass automates this workflow by extracting text from up to 3 PDF research papers and generating a cohesive, structured literature analysis in seconds.

---

## Key Features

* ** Multi-Paper Extraction:** Upload up to 3 PDFs for simultaneous text extraction and cross-paper intelligence.
* ** Individual Paper Summaries:** Automatically breaks down each paper into its *Problem Statement*, *Methodology*, *Results*, *Conclusion*, and *Key Contributions*.
* ** Cross-Paper Synthesis:** Finds overarching **Common Themes**, **Shared Limitations**, and **Future Directions** across all uploaded papers.
* ** Research Gap Identification:** Pinpoints unexplored research gaps to help frame new research questions or dissertation topics.
* ** Instant Literature Review:** Generates a publication-ready, integrated literature review paragraph connecting all source materials.
* ** "Explain Like I'm 15" (ELI15):** Translates complex academic jargon into intuitive, accessible summaries without sacrificing accuracy.
* ** Ultra-Fast Processing:** Powered by Groq's high-speed inference engine using the **Llama 3.3 70B Versatile** model.
* ** Privacy-Conscious Architecture:** In-memory PDF text extraction—your files are processed transiently and never stored on disk.

---

##  Tech Stack

* **Backend:** Python, Flask, `pypdf`
* **AI Engine:** Groq API (`llama-3.3-70b-versatile`)
* **Frontend:** HTML5, Tailwind CSS, JavaScript
* **Environment & Deployment:** `python-dotenv`, Gunicorn, Render
