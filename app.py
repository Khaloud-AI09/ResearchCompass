import os
import json
import re
import traceback
from flask import Flask, request, jsonify, render_template_string
import pypdf
from groq import Groq

app = Flask(__name__)
# Try to initialize Groq client (requires GROQ_API_KEY environment variable)
try:
    groq_client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
except Exception as e:
    groq_client = None
    print(f"Warning: Groq client not initialized. {e}")

HTML_HEAD = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel ="icon" type = "image/jpg"href ="logo.jpg">
    <title>Research Compass | AI Literature Review</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <script src="https://unpkg.com/lucide@latest"></script>
    <style>
        body { font-family: 'Inter', sans-serif; background-color: #f8fafc; }
        .glass-panel { background: rgba(255, 255, 255, 0.95); backdrop-filter: blur(10px); border: 1px solid rgba(226, 232, 240, 0.8); }
        .gradient-text { background: linear-gradient(135deg, #2563eb, #7c3aed); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .drag-active { border-color: #3b82f6; background-color: #eff6ff; }
        .loader { border: 4px solid #f3f3f3; border-top: 4px solid #3b82f6; border-radius: 50%; width: 40px; height: 40px; animation: spin 1s linear infinite; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        .fade-in { animation: fadeIn 0.5s ease-in-out; }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
        @media print {
            .no-print { display: none !important; }
            body { background: white; }
            .glass-panel { border: none; box-shadow: none; }
        }
    </style>
</head>
<body class="text-slate-800 min-h-screen flex flex-col">
"""

HTML_NAV_HERO = """
    <!-- Navigation -->
    <nav class="glass-panel sticky top-0 z-50 px-6 py-4 flex justify-between items-center shadow-sm no-print">
        <div class="flex items-center space-x-2">
            <i data-lucide="compass" class="w-8 h-8 text-blue-600"></i>
            <span class="text-xl font-bold text-slate-900">Research Compass</span>
        </div>
        <div>
            <span class="text-sm font-medium text-slate-500 bg-slate-100 px-3 py-1 rounded-full">Powered by Llama 3.3 70B</span>
        </div>
    </nav>

    <!-- Main Content -->
    <main class="flex-grow container mx-auto px-4 py-8 max-w-6xl">
        
        <!-- Upload Section -->
        <div id="upload-section" class="flex flex-col items-center justify-center py-12 fade-in">
            <div class="text-center mb-10 max-w-2xl">
                <h1 class="text-5xl font-bold mb-4 tracking-tight"><span class="gradient-text">Navigate</span> the world of research.</h1>
                <p class="text-lg text-slate-600">Upload up to 3 research papers (PDFs). Our AI will instantly synthesize common themes, extract key contributions, identify research gaps, and generate a structured literature review.</p>
            </div>

            <div id="dropzone" class="w-full max-w-3xl glass-panel rounded-3xl border-2 border-dashed border-slate-300 p-12 text-center cursor-pointer transition-all hover:border-blue-500 hover:shadow-lg relative">
                <input type="file" id="file-input" multiple accept=".pdf" class="absolute inset-0 w-full h-full opacity-0 cursor-pointer z-10" />
                <div class="flex flex-col items-center pointer-events-none">
                    <div class="w-16 h-16 bg-blue-50 rounded-full flex items-center justify-center mb-4">
                        <i data-lucide="upload-cloud" class="w-8 h-8 text-blue-600"></i>
                    </div>
                    <h3 class="text-xl font-semibold mb-2">Drag & Drop your PDFs here</h3>
                    <p class="text-slate-500 text-sm">Supports up to 3 PDF files. Max size per file: 10MB.</p>
                </div>
            </div>

            <!-- File List -->
            <div id="file-list" class="w-full max-w-3xl mt-6 space-y-3"></div>

            <!-- Action Area -->
            <div class="mt-8 text-center w-full max-w-3xl hidden" id="action-area">
                <button id="analyze-btn" class="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 px-8 rounded-full shadow-lg transition-transform transform hover:scale-105 flex items-center justify-center mx-auto space-x-2">
                    <i data-lucide="sparkles" class="w-5 h-5"></i>
                    <span>Analyze Papers</span>
                </button>
            </div>
            
            <div id="error-message" class="mt-4 text-red-500 text-sm hidden font-medium"></div>
        </div>
"""

HTML_LOADING = """
        <!-- Loading State -->
        <div id="loading-section" class="hidden flex-col items-center justify-center py-20 fade-in">
            <div class="loader mb-6"></div>
            <h2 class="text-2xl font-semibold text-slate-800 mb-2" id="loading-text">Extracting academic insights...</h2>
            <p class="text-slate-500 max-w-md text-center">Please wait while the Llama 3.3 model analyzes your documents. This can take 15-30 seconds depending on document length.</p>
        </div>
"""

HTML_RESULTS = """
        <!-- Results Section -->
        <div id="results-section" class="hidden fade-in space-y-10">
            <div class="flex justify-between items-center mb-8 no-print">
                <h2 class="text-3xl font-bold text-slate-900">Analysis Results</h2>
                <div class="space-x-4">
                    <button id="new-analysis-btn" class="text-blue-600 hover:text-blue-800 font-medium px-4 py-2 bg-blue-50 rounded-lg transition-colors">Start New Analysis</button>
                    <button onclick="window.print()" class="bg-slate-900 hover:bg-slate-800 text-white font-medium px-4 py-2 rounded-lg transition-colors shadow-md flex inline-flex items-center space-x-2">
                        <i data-lucide="printer" class="w-4 h-4"></i>
                        <span>Export Report</span>
                    </button>
                </div>
            </div>

            <!-- Synthesis Output -->
            <div class="glass-panel rounded-2xl p-8 shadow-sm">
                <div class="flex items-center space-x-3 mb-6 border-b border-slate-200 pb-4">
                    <div class="p-2 bg-purple-100 rounded-lg"><i data-lucide="network" class="w-6 h-6 text-purple-600"></i></div>
                    <h3 class="text-2xl font-semibold text-slate-800">Literature Synthesis</h3>
                </div>
                
                <div class="space-y-8">
                    <div>
                        <h4 class="text-lg font-bold text-slate-800 mb-3 flex items-center"><i data-lucide="book-open" class="w-5 h-5 mr-2 text-blue-500"></i> Literature Review</h4>
                        <p id="res-lit-review" class="text-slate-700 leading-relaxed bg-slate-50 p-4 rounded-xl border border-slate-100"></p>
                    </div>

                    <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div class="bg-indigo-50/50 p-5 rounded-xl border border-indigo-100">
                            <h4 class="text-md font-bold text-indigo-900 mb-3 flex items-center"><i data-lucide="git-merge" class="w-4 h-4 mr-2"></i> Common Themes</h4>
                            <ul id="res-themes" class="list-disc pl-5 text-slate-700 space-y-1 text-sm"></ul>
                        </div>
                        <div class="bg-red-50/50 p-5 rounded-xl border border-red-100">
                            <h4 class="text-md font-bold text-red-900 mb-3 flex items-center"><i data-lucide="alert-triangle" class="w-4 h-4 mr-2"></i> Common Limitations</h4>
                            <ul id="res-limitations" class="list-disc pl-5 text-slate-700 space-y-1 text-sm"></ul>
                        </div>
                        <div class="bg-amber-50/50 p-5 rounded-xl border border-amber-100">
                            <h4 class="text-md font-bold text-amber-900 mb-3 flex items-center"><i data-lucide="target" class="w-4 h-4 mr-2"></i> Research Gaps</h4>
                            <ul id="res-gaps" class="list-disc pl-5 text-slate-700 space-y-1 text-sm"></ul>
                        </div>
                        <div class="bg-emerald-50/50 p-5 rounded-xl border border-emerald-100">
                            <h4 class="text-md font-bold text-emerald-900 mb-3 flex items-center"><i data-lucide="lightbulb" class="w-4 h-4 mr-2"></i> Future Work</h4>
                            <ul id="res-future" class="list-disc pl-5 text-slate-700 space-y-1 text-sm"></ul>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Individual Papers -->
            <div id="papers-container" class="space-y-6">
                <!-- Injected via JS -->
            </div>
        </div>
    </main>
"""

HTML_FOOTER_JS = """
    <footer class="bg-slate-900 text-slate-400 py-6 text-center text-sm no-print">
        <p>Built by Khaloud Altaf Mir. &copy; 2026 Research Compass.</p>
    </footer>

    <script>
        // Initialize Icons
        lucide.createIcons();

        // State variables
        let selectedFiles = [];
        const MAX_FILES = 3;

        // DOM Elements
        const fileInput = document.getElementById('file-input');
        const dropzone = document.getElementById('dropzone');
        const fileList = document.getElementById('file-list');
        const actionArea = document.getElementById('action-area');
        const analyzeBtn = document.getElementById('analyze-btn');
        const errorMsg = document.getElementById('error-message');
        const uploadSection = document.getElementById('upload-section');
        const loadingSection = document.getElementById('loading-section');
        const resultsSection = document.getElementById('results-section');
        const newAnalysisBtn = document.getElementById('new-analysis-btn');

        // Event Listeners for Drag and Drop
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            dropzone.addEventListener(eventName, preventDefaults, false);
        });

        function preventDefaults(e) {
            e.preventDefault();
            e.stopPropagation();
        }

        ['dragenter', 'dragover'].forEach(eventName => {
            dropzone.addEventListener(eventName, () => dropzone.classList.add('drag-active'), false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            dropzone.addEventListener(eventName, () => dropzone.classList.remove('drag-active'), false);
        });

        dropzone.addEventListener('drop', handleDrop, false);
        fileInput.addEventListener('change', handleFileSelect, false);

        // File Handling Logic
        function handleDrop(e) {
            const dt = e.dataTransfer;
            const files = dt.files;
            handleFiles(files);
        }

        function handleFileSelect(e) {
            const files = e.target.files;
            handleFiles(files);
        }

        function handleFiles(files) {
            errorMsg.classList.add('hidden');
            const newFiles = Array.from(files).filter(file => file.type === 'application/pdf');
            
            if (newFiles.length !== files.length) {
                showError("Only PDF files are supported.");
            }

            const totalFiles = selectedFiles.length + newFiles.length;
            if (totalFiles > MAX_FILES) {
                showError(`You can only upload up to ${MAX_FILES} papers at once.`);
                return;
            }

            selectedFiles = [...selectedFiles, ...newFiles];
            updateFileUI();
        }

        function updateFileUI() {
            fileList.innerHTML = '';
            
            selectedFiles.forEach((file, index) => {
                const size = (file.size / (1024 * 1024)).toFixed(2);
                const fileDiv = document.createElement('div');
                fileDiv.className = 'flex items-center justify-between bg-white p-4 rounded-xl shadow-sm border border-slate-200 fade-in';
                fileDiv.innerHTML = `
                    <div class="flex items-center space-x-4 overflow-hidden">
                        <div class="bg-red-100 p-2 rounded-lg"><i data-lucide="file-text" class="w-5 h-5 text-red-600"></i></div>
                        <div class="truncate text-left">
                            <p class="text-sm font-semibold text-slate-800 truncate">${file.name}</p>
                            <p class="text-xs text-slate-500">${size} MB</p>
                        </div>
                    </div>
                    <button onclick="removeFile(${index})" class="text-slate-400 hover:text-red-500 transition-colors p-2">
                        <i data-lucide="x" class="w-5 h-5"></i>
                    </button>
                `;
                fileList.appendChild(fileDiv);
            });

            lucide.createIcons();

            if (selectedFiles.length > 0) {
                actionArea.classList.remove('hidden');
            } else {
                actionArea.classList.add('hidden');
            }
        }

        window.removeFile = function(index) {
            selectedFiles.splice(index, 1);
            updateFileUI();
        }

        function showError(msg) {
            errorMsg.textContent = msg;
            errorMsg.classList.remove('hidden');
        }

        // Analysis API Call
        analyzeBtn.addEventListener('click', async () => {
            if (selectedFiles.length === 0) return;
            
            errorMsg.classList.add('hidden');
            uploadSection.classList.add('hidden');
            loadingSection.classList.remove('hidden');
            loadingSection.classList.add('flex');

            const formData = new FormData();
            selectedFiles.forEach((file, i) => {
                formData.append('files', file);
            });

            try {
                const response = await fetch('/api/analyze', {
                    method: 'POST',
                    body: formData
                });

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.error || 'Failed to analyze papers.');
                }

                renderResults(data);
                
                loadingSection.classList.add('hidden');
                loadingSection.classList.remove('flex');
                resultsSection.classList.remove('hidden');
                
            } catch (err) {
                loadingSection.classList.add('hidden');
                loadingSection.classList.remove('flex');
                uploadSection.classList.remove('hidden');
                showError(err.message);
            }
        });

        // Render Results Logic
        function renderResults(data) {
            // Synthesis Data
            document.getElementById('res-lit-review').textContent = data.synthesis.literature_review;
            
            const listRenderer = (id, items) => {
                const ul = document.getElementById(id);
                ul.innerHTML = '';
                items.forEach(item => {
                    const li = document.createElement('li');
                    li.textContent = item;
                    ul.appendChild(li);
                });
            };

            listRenderer('res-themes', data.synthesis.common_themes);
            listRenderer('res-limitations', data.synthesis.common_limitations);
            listRenderer('res-gaps', data.synthesis.potential_research_gaps);
            listRenderer('res-future', data.synthesis.future_work);

            // Individual Papers
            const papersContainer = document.getElementById('papers-container');
            papersContainer.innerHTML = '';

            data.papers.forEach((paper, i) => {
                const paperDiv = document.createElement('div');
                paperDiv.className = 'glass-panel rounded-2xl p-8 shadow-sm break-inside-avoid';
                
                let summaryHtml = paper.summary.map(s => `<li>${s}</li>`).join('');
                let contribHtml = paper.key_contributions.map(c => `<li>${c}</li>`).join('');

                paperDiv.innerHTML = `
                    <div class="flex items-start space-x-4 mb-6">
                        <div class="bg-blue-100 text-blue-800 font-bold w-10 h-10 rounded-full flex items-center justify-center shrink-0 mt-1">${i+1}</div>
                        <div>
                            <h3 class="text-xl font-bold text-slate-900">${paper.title}</h3>
                        </div>
                    </div>
                    
                    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
                        <div class="lg:col-span-2 space-y-6">
                            <div>
                                <h4 class="text-sm uppercase tracking-wider font-bold text-slate-500 mb-2">Key Summaries</h4>
                                <ul class="list-disc pl-5 text-slate-700 space-y-1 text-sm bg-white p-4 rounded-xl border border-slate-100">${summaryHtml}</ul>
                            </div>
                            
                            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                                <div class="bg-slate-50 p-4 rounded-xl border border-slate-100">
                                    <h4 class="text-xs uppercase tracking-wider font-bold text-slate-500 mb-1">Problem Statement</h4>
                                    <p class="text-sm text-slate-700">${paper.problem_statement}</p>
                                </div>
                                <div class="bg-slate-50 p-4 rounded-xl border border-slate-100">
                                    <h4 class="text-xs uppercase tracking-wider font-bold text-slate-500 mb-1">Methodology</h4>
                                    <p class="text-sm text-slate-700">${paper.methodology}</p>
                                </div>
                                <div class="bg-slate-50 p-4 rounded-xl border border-slate-100">
                                    <h4 class="text-xs uppercase tracking-wider font-bold text-slate-500 mb-1">Results</h4>
                                    <p class="text-sm text-slate-700">${paper.results}</p>
                                </div>
                                <div class="bg-slate-50 p-4 rounded-xl border border-slate-100">
                                    <h4 class="text-xs uppercase tracking-wider font-bold text-slate-500 mb-1">Conclusion</h4>
                                    <p class="text-sm text-slate-700">${paper.conclusion}</p>
                                </div>
                            </div>
                        </div>
                        
                        <div class="space-y-6">
                            <div class="bg-yellow-50/80 p-5 rounded-xl border border-yellow-200">
                                <h4 class="text-md font-bold text-yellow-900 mb-2 flex items-center"><i data-lucide="smile" class="w-4 h-4 mr-2"></i> Explain Like I'm 15</h4>
                                <p class="text-sm text-slate-700 leading-relaxed">${paper.eli15}</p>
                            </div>
                            <div>
                                <h4 class="text-sm uppercase tracking-wider font-bold text-slate-500 mb-2">Key Contributions</h4>
                                <ul class="list-disc pl-5 text-slate-700 space-y-1 text-sm">${contribHtml}</ul>
                            </div>
                        </div>
                    </div>
                `;
                papersContainer.appendChild(paperDiv);
            });
            
            lucide.createIcons();
        }

        // Reset UI
        newAnalysisBtn.addEventListener('click', () => {
            selectedFiles = [];
            updateFileUI();
            resultsSection.classList.add('hidden');
            uploadSection.classList.remove('hidden');
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });

    </script>
</body>
</html>
"""

# Assemble full HTML payload
MAIN_HTML = HTML_HEAD + HTML_NAV_HERO + HTML_LOADING + HTML_RESULTS + HTML_FOOTER_JS

def extract_text_from_pdf(file_stream, max_chars=12000):
    """
    Extracts text from an in-memory PDF file stream using pypdf.
    Truncates text to max_chars to prevent overflowing LLM context bounds.
    """
    try:
        reader = pypdf.PdfReader(file_stream)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
            if len(text) > max_chars * 1.5: 
                break
        
        # Clean up whitespace and truncate
        cleaned_text = re.sub(r'\s+', ' ', text).strip()
        
        # Take the first ~80% of allowed context from beginning (intro, methods) 
        # and last ~20% from the end (conclusion) if it's very long
        if len(cleaned_text) > max_chars:
            head_len = int(max_chars * 0.8)
            tail_len = int(max_chars * 0.2)
            cleaned_text = cleaned_text[:head_len] + "\n\n...[TEXT TRUNCATED]...\n\n" + cleaned_text[-tail_len:]
            
        return cleaned_text
    except Exception as e:
        print(f"Error extracting PDF: {e}")
        return None

def get_analysis_prompt(papers_data):
    """
    Constructs the prompt for the Llama 3.3 model, instructing it to analyze
    the provided paper texts and return a specific JSON schema.
    """
    system_prompt = (
        "You are an expert research assistant helping university students understand academic papers. "
        "Analyze the provided text and provide concise, structured, and academically accurate outputs. "
        "You MUST respond ONLY with a valid JSON object matching the requested schema. "
        "Do not include markdown code blocks, introductory text, or explanatory text outside the JSON."
    )
    
    # Constructing user prompt with the paper texts
    user_prompt = "Here are the research papers for analysis:\n\n"
    for i, paper_text in enumerate(papers_data):
        user_prompt += f"--- START OF PAPER {i+1} ---\n{paper_text}\n--- END OF PAPER {i+1} ---\n\n"
        
    user_prompt += """
    Based on the papers provided above, generate a JSON object with the following exact structure:
    {
      "papers": [
        {
          "title": "Title of the paper (extract from text or infer)",
          "summary": ["Bullet 1", "Bullet 2", "Bullet 3", "Bullet 4", "Bullet 5"],
          "problem_statement": "Concise statement of the problem addressed",
          "methodology": "Brief description of the methods used",
          "results": "Key findings or results",
          "conclusion": "Main conclusion of the paper",
          "key_contributions": ["Contribution 1", "Contribution 2"],
          "eli15": "Explain the core concept of this paper as if I am 15 years old, keep it simple and relatable."
        }
      ],
      "synthesis": {
        "common_themes": ["Theme 1", "Theme 2"],
        "common_limitations": ["Limitation 1", "Limitation 2"],
        "potential_research_gaps": ["Gap 1", "Gap 2"],
        "future_work": ["Suggestion 1", "Suggestion 2"],
        "literature_review": "A structured 2-3 paragraph literature review synthesizing all provided papers, discussing how they relate to each other, contrast, or build upon similar themes."
      }
    }
    
    Ensure the 'papers' array has exactly one object for EACH paper provided.
    Ensure strict valid JSON. Do not write anything other than JSON.
    """
    return system_prompt, user_prompt

@app.route('/', methods=['GET'])
def index():
    # Render the consolidated HTML string
    return render_template_string(MAIN_HTML)

@app.route('/api/analyze', methods=['POST'])
def analyze():
    # Verify AI client is available
    if not groq_client:
        return jsonify({"error": "Server error: GROQ_API_KEY environment variable is missing or invalid. Please check the backend configuration."}), 500

    # Verify files in request
    if 'files' not in request.files:
        return jsonify({"error": "No files uploaded."}), 400

    files = request.files.getlist('files')
    if len(files) == 0:
        return jsonify({"error": "No files selected."}), 400
        
    if len(files) > 3:
        return jsonify({"error": "Maximum of 3 files allowed."}), 400

    papers_text = []
    for file in files:
        if file.filename.endswith('.pdf'):
            extracted_text = extract_text_from_pdf(file)
            if not extracted_text or len(extracted_text.strip()) < 50:
                return jsonify({"error": f"Failed to extract meaningful text from {file.filename}. It might be a scanned image."}), 400
            papers_text.append(extracted_text)
        else:
            return jsonify({"error": f"Invalid file type: {file.filename}. Only PDFs are allowed."}), 400

    system_prompt, user_prompt = get_analysis_prompt(papers_text)
    
    try:
        completion = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.2, # Low temperature for more factual, consistent responses
            response_format={"type": "json_object"}
        )
        
        # Parse the JSON response
        response_content = completion.choices[0].message.content
        
        # Clean up in case the LLM wrapped it in markdown code blocks despite instructions
        if response_content.startswith("```json"):
            response_content = response_content[7:]
        if response_content.endswith("```"):
            response_content = response_content[:-3]
            
        data = json.loads(response_content.strip())
        
        # Basic validation of the returned structure
        if "papers" not in data or "synthesis" not in data:
            raise ValueError("LLM returned incomplete structure.")
            
        return jsonify(data)
        
    except Exception as e:
        print("Analysis Error:", traceback.format_exc())
        return jsonify({"error": f"AI Analysis failed: {str(e)}. Please try again."}), 500

if __name__ == '__main__':
    # Print instructions for the user locally
    print("="*60)
    print("Research Compass - AI Literature Review")
    print("="*60)
    print("Ensure you have set the GROQ_API_KEY environment variable.")
    print("Example: export GROQ_API_KEY='gsk_your_key_here'")
    print("Install requirements: pip install flask pypdf groq")
    print("Starting server on http://127.0.0.1:5000/")
    print("="*60)
    
    # Run the application
    app.run(debug=True, host='0.0.0.0', port=5000)
