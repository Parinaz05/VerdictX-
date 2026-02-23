# PDF Evaluation System - README

## Overview

This system provides intelligent extraction and evaluation of hackathon projects from PDF files. It uses both AI-powered (LLM) and heuristic-based methods to extract problem statements and solutions, then runs a comprehensive evaluation pipeline.

## Features

- **Intelligent PDF Processing**: Extracts text from PDF files
- **Smart Content Extraction**: Uses LLM or heuristics to identify problem statements and solutions
- **Comprehensive Evaluation**: Multi-judge scoring system with similarity detection
- **Rule-based Analysis**: Checks for implementation details, revenue models, scalability
- **Ethics & Bias Detection**: Identifies potential ethical concerns
- **Database Persistence**: Stores all results for later retrieval
- **Batch Processing**: Evaluate multiple PDFs at once

## Prerequisites

1. **Python 3.8+**
2. **Required packages**:
   ```bash
   pip install PyPDF2 requests sentence-transformers numpy pandas streamlit
   ```

3. **Ollama (Optional but recommended for LLM-based extraction)**:
   - Install from: https://ollama.ai
   - Pull the mistral model:
     ```bash
     ollama pull mistral
     ```
   - Start Ollama server:
     ```bash
     ollama serve
     ```

## Project Structure

```
app/
├── pdf_service.py              # PDF text extraction and intelligent content parsing
├── pdf_evaluator.py            # Main PDF evaluation script (single + batch mode)
├── test_pdf_evaluation.py      # Test suite with sample data
├── evaluation_pipeline.py      # Complete evaluation pipeline
├── scorer.py                   # Multi-judge LLM scoring
├── embedding_services.py       # Similarity detection using embeddings
├── rule_engine.py              # Rule-based analysis
├── bias_checker.py             # Ethics and bias detection
├── database.py                 # SQLite database for persistence
└── evaluation_dataset.py       # Reference dataset for similarity comparison
```

## Quick Start

### 1. Test with Sample Data (No PDF required)

```bash
python test_pdf_evaluation.py
```

This runs a complete test suite with sample project text:
- Tests heuristic extraction
- Tests LLM extraction (if Ollama running)
- Runs full evaluation pipeline
- Saves results to `test_evaluation_results.json`

### 2. Evaluate a Single PDF

```bash
python pdf_evaluator.py path/to/project.pdf
```

With custom names:
```bash
python pdf_evaluator.py path/to/project.pdf "My Amazing Project" "Team Alpha"
```

### 3. Batch Evaluate Multiple PDFs

```bash
python pdf_evaluator.py --batch path/to/pdfs_folder/
```

## How It Works

### Step 1: PDF Text Extraction

The system extracts all text from the PDF using PyPDF2:

```python
from pdf_service import extract_pdf_text

text = extract_pdf_text("project.pdf")
```

### Step 2: Intelligent Content Extraction

Two methods are available:

#### A. LLM-based Extraction (Recommended)

Uses Ollama's mistral model to intelligently identify problem and solution sections:

```python
from pdf_service import extract_problem_and_solution

result = extract_problem_and_solution(pdf_text, use_llm=True)
problem = result['problem_statement']
solution = result['solution']
```

#### B. Heuristic Extraction (Fallback)

Uses keyword matching and section headers when LLM is unavailable:

```python
result = extract_problem_and_solution(pdf_text, use_llm=False)
```

### Step 3: Comprehensive Evaluation

The evaluation pipeline analyzes the project across multiple dimensions:

```python
from evaluation_pipeline import EvaluationPipeline

pipeline = EvaluationPipeline()
results = pipeline.evaluate_and_persist(
    project_name="My Project",
    team_name="My Team",
    problem=problem_statement,
    solution=solution_description
)
```

#### Evaluation Components:

1. **Multi-Judge LLM Scoring** (3 judges):
   - Technical Judge: Technical feasibility and depth
   - Social Impact Judge: Societal impact and ethics
   - Business Feasibility Judge: Market fit and sustainability
   
   Criteria (0-10 scale):
   - Relevance
   - Feasibility
   - Innovation
   - Impact
   - Scalability
   - Technical Depth

2. **Similarity Detection**:
   - Compares against 50+ reference projects
   - Uses sentence embeddings for semantic similarity
   - Identifies derivative ideas

3. **Rule-based Analysis**:
   - Implementation details check
   - Revenue model assessment
   - Scalability pathway review
   - Cost feasibility check

4. **Ethics & Bias Check**:
   - Detects hype word over-reliance
   - Identifies privacy/surveillance risks
   - Flags potentially discriminatory logic

### Step 4: Results

The system provides:

- **Final Score**: Weighted combination of all factors (0-10)
- **Component Scores**: Individual criterion scores
- **Similarity Analysis**: Most similar existing projects
- **Detailed Feedback**: Strengths, weaknesses, improvements
- **Actionable Insights**: Specific improvement recommendations

Results are:
- Displayed in console
- Saved to database
- Exported as JSON for further analysis

## Example Usage

### Python Script

```python
from pdf_evaluator import evaluate_pdf

result = evaluate_pdf(
    pdf_path="hackathon_project.pdf",
    project_name="SmartCity Dashboard",
    team_name="Urban Innovators",
    use_llm_extraction=True,
    verbose=True
)

if result.get("success"):
    eval_result = result["evaluation_result"]
    print(f"Final Score: {eval_result['final_score']}/10")
    print(f"Similar to: {eval_result['similar_to']}")
else:
    print(f"Error: {result.get('error')}")
```

### Command Line

```bash
# Single PDF with auto-generated names
python pdf_evaluator.py project.pdf

# Single PDF with custom names
python pdf_evaluator.py project.pdf "AI Health Monitor" "MedTech Team"

# Batch processing
python pdf_evaluator.py --batch ./submissions/

# Run tests
python test_pdf_evaluation.py
python test_pdf_evaluation.py --simple   # Heuristic extraction only
python test_pdf_evaluation.py --llm      # LLM extraction only
python test_pdf_evaluation.py --eval     # Full evaluation only
```

## PDF Format Recommendations

For best extraction results, PDFs should:

1. **Contain clear section headers**:
   - "Problem Statement" or "Problem" or "Challenge"
   - "Solution" or "Approach" or "Proposal"

2. **Be text-based** (not scanned images)

3. **Include key information**:
   - Problem description with context
   - Technical implementation details
   - Revenue/business model
   - Scalability approach
   - Repository links, demos, prototypes

4. **Avoid**:
   - Excessive use of buzzwords without justification
   - Unrealistic cost requirements (>$10k hardware)
   - Privacy concerns without mitigation
   - Purely social platform ideas without clear problem-solving

## Evaluation Criteria Details

### Component Weights in Final Score:

- LLM Multi-Judge Score: 60%
- Rule-based Score: 20%
- Novelty/Uniqueness: 10%
- Ethics Score: 10%

### Judge-Specific Weights:

- Relevance: 20%
- Feasibility: 20%
- Innovation (adjusted for similarity): 20%
- Impact: 20%
- Scalability: 10%
- Technical Depth: 10%

### Similarity Thresholds:

- **< 0.75**: Unique idea
- **0.75 - 0.85**: Similar to existing projects
- **≥ 0.85**: Derivative (significant penalty)

## Output Files

Running the evaluator creates:

1. **Database Entry**: `hackathon_projects.db`
   - Projects table
   - Embeddings table
   - Scores table

2. **JSON Results**: `evaluation_result_<name>_<timestamp>.json`
   - Complete evaluation details
   - Extraction metadata
   - Judge feedback

3. **Test Results**: `test_evaluation_results.json` (when running tests)

## Troubleshooting

### LLM Extraction Fails

**Symptom**: "LLM unavailable" or "__ERROR__" messages

**Solution**:
1. Check if Ollama is running: `ollama list`
2. Start Ollama server: `ollama serve`
3. Ensure mistral model is installed: `ollama pull mistral`
4. System will automatically fall back to heuristic extraction

### PDF Text Extraction Returns Empty

**Symptom**: "Failed to extract text from PDF"

**Solution**:
- Ensure PDF is text-based (not scanned image)
- Try converting scanned PDFs with OCR first
- Check file permissions

### Low Scores

**Common Reasons**:
- Missing implementation details → Add technical architecture, tech stack
- No revenue model → Describe monetization strategy
- High similarity → Ensure unique value proposition
- No scalability plan → Describe growth infrastructure
- Excessive buzzwords → Justify technology choices

### Database Locked

**Symptom**: "Database is locked"

**Solution**:
- Close all Streamlit instances
- Delete `hackathon_projects.db` to start fresh
- Ensure single database connection

## Integration with Streamlit UI

The PDF upload functionality is already integrated in the main Streamlit app (`app.py`):

```python
uploaded_pdf = st.file_uploader("Upload Solution PDF (optional)", type=["pdf"])

if uploaded_pdf:
    solution_text = extract_pdf_text(uploaded_pdf)
```

To add intelligent extraction to UI:

```python
from pdf_service import process_pdf_for_evaluation

if uploaded_pdf:
    result = process_pdf_for_evaluation(uploaded_pdf, use_llm=True)
    problem_text = result.get('problem_statement', '')
    solution_text = result.get('solution', '')
    
    # Pre-fill the text areas
    if not problem:
        problem = st.text_area("Problem Statement", value=problem_text)
    if not solution_manual:
        solution_manual = st.text_area("Solution", value=solution_text)
```

## Advanced Usage

### Custom Evaluation Weights

Modify weights in `scorer.py`:

```python
llm_overall = (
    averaged.get("relevance_score", 0) * 0.3 +        # Changed from 0.2
    averaged.get("feasibility_score", 0) * 0.25 +     # Changed from 0.2
    uniqueness * 0.15 +                               # Changed from 0.2
    averaged.get("impact_score", 0) * 0.15 +          # Changed from 0.2
    averaged.get("scalability_score", 0) * 0.1 +
    averaged.get("technical_depth_score", 0) * 0.05
)
```

### Add Custom Rules

Edit `rule_engine.py`:

```python
def analyze(self, problem_text: str, solution_text: str):
    # Add custom check
    if "open source" not in text.lower():
        deductions.append("No mention of open source — community score reduced")
        total_penalty += 1.0
```

### Extend Dataset

Add more reference projects to `evaluation_dataset.py` for better similarity detection.

## Performance

- **Single PDF**: ~10-30 seconds (with LLM)
- **Single PDF**: ~2-5 seconds (heuristic only)
- **Batch 10 PDFs**: ~2-5 minutes (with LLM)

## License

MIT License - Feel free to use and modify for your hackathon!

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review test outputs: `python test_pdf_evaluation.py`
3. Inspect database: Use SQLite browser on `hackathon_projects.db`

## Future Enhancements

Potential improvements:
- [ ] OCR support for scanned PDFs
- [ ] Multi-language support
- [ ] Video pitch analysis
- [ ] GitHub repository analysis
- [ ] Live demo testing
- [ ] Team composition analysis
- [ ] Market research integration
