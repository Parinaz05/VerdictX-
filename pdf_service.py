from PyPDF2 import PdfReader as pdf_r
from PyPDF2 import PdfReader
import io
import requests
import json
import re


def extractTextFromPDF(file_name):
    """Legacy function - extracts text from PDF file by path."""
    with open(file_name, "rb") as file:
        reader_pointer = pdf_r(file)
        print(reader_pointer.pages[0])
        
        total_pages = len(reader_pointer.pages)
        
        text = list()
        for page_no in range(total_pages-1):
            page = reader_pointer.pages[page_no]
            text.append(page.extract_text())
        
        file.close()
    
    return text


def extract_pdf_text(file):
    """Extract text from a PDF file or a file-like object (Streamlit UploadedFile).

    Accepts a path string or an object with a .read() method. Returns extracted text
    or empty string on failure.
    """
    try:
        # If file has a read() method (Streamlit UploadedFile), read bytes and wrap in BytesIO
        if hasattr(file, "read"):
            raw = file.read()
            if not raw:
                return ""
            reader = PdfReader(io.BytesIO(raw))
        else:
            # Assume file is a path-like
            reader = PdfReader(file)

        text = ""
        for page in reader.pages:
            try:
                content = page.extract_text()
            except Exception:
                content = None
            if content:
                text += content + "\n"

        return text
    except Exception:
        return ""


def _query_ollama(prompt: str, model="mistral", max_tokens=500):
    """Query Ollama LLM for text analysis."""
    try:
        resp = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "num_predict": max_tokens,
                    "temperature": 0.3
                }
            },
            timeout=90
        )
        
        resp.raise_for_status()
        data = resp.json()
        
        return data.get("response", "")
    
    except requests.exceptions.RequestException as e:
        print(f"OLLAMA ERROR: {e}")
        return f"__ERROR__:{str(e)}"


def _extract_json(raw: str):
    """Extract JSON from LLM response."""
    if not raw:
        return None
    
    # Try direct parse
    try:
        return json.loads(raw)
    except:
        pass
    
    # Extract JSON block
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except:
            return None
    
    return None


def extract_problem_and_solution(pdf_text: str, use_llm=True):
    """
    Extract or generate problem statement and solution from PDF text.
    This function intelligently analyzes scattered information throughout the document.
    
    Args:
        pdf_text: Raw text extracted from PDF
        use_llm: Whether to use LLM for intelligent extraction (default: True)
    
    Returns:
        dict with 'problem_statement' and 'solution' keys
    """
    if not pdf_text or len(pdf_text.strip()) < 50:
        return {
            "problem_statement": "",
            "solution": "",
            "error": "PDF text too short or empty"
        }
    
    if use_llm:
        # Use LLM to intelligently extract problem and solution from scattered information
        prompt = f"""
You are an expert document analyzer specializing in extracting project information from hackathon submissions.

The text below is from a hackathon project PDF. The information may be scattered throughout the document in various formats - it might be in paragraphs, bullet points, slides, or mixed content. There may NOT be clear section headers.

Your task is to carefully read and understand the ENTIRE text, then extract:

1. PROBLEM STATEMENT: What problem or challenge is this project addressing? Look for:
   - Pain points mentioned
   - Current limitations or gaps
   - User needs or market gaps
   - Motivation for the project
   - Background context

2. SOLUTION: What is the proposed solution? Look for:
   - The main idea or approach
   - Technical implementation details
   - Features and functionality
   - Architecture or design
   - Technologies used
   - How it solves the problem
   - Unique aspects or innovations

Analyze the COMPLETE text below (may be scattered across sections):

{pdf_text[:4500]}

IMPORTANT INSTRUCTIONS:
- READ THE ENTIRE TEXT carefully before extracting
- The information may be scattered - piece it together
- Synthesize information from multiple parts of the document
- Be comprehensive - include all relevant details you find
- Return ONLY valid JSON (no markdown, no code blocks, no extra text)
- If information is unclear, make intelligent inferences based on context

Return format:
{{
    "problem_statement": "Comprehensive description of the problem/challenge being addressed, synthesized from all relevant parts of the document",
    "solution": "Detailed description of the proposed solution including technical approach, features, implementation details, and how it addresses the problem - synthesized from all relevant information found"
}}
"""
        
        raw_response = _query_ollama(prompt, max_tokens=1200)
        
        if "__ERROR__" in raw_response:
            # Fallback to simple extraction
            return _simple_extraction(pdf_text)
        
        parsed = _extract_json(raw_response)
        
        if parsed and "problem_statement" in parsed and "solution" in parsed:
            return {
                "problem_statement": parsed.get("problem_statement", "").strip(),
                "solution": parsed.get("solution", "").strip(),
                "extraction_method": "llm"
            }
        else:
            # LLM failed to return proper JSON, use simple extraction
            return _simple_extraction(pdf_text)
    else:
        return _simple_extraction(pdf_text)


def _simple_extraction(pdf_text: str):
    """
    Enhanced heuristic-based extraction when LLM is unavailable.
    Better handles scattered information by analyzing entire document context.
    """
    text = pdf_text.strip()
    problem = ""
    solution = ""
    
    # Common section headers and keywords
    problem_keywords = ["problem", "challenge", "issue", "motivation", "background", "pain point", 
                       "difficulty", "gap", "need", "current situation", "existing"]
    solution_keywords = ["solution", "approach", "proposal", "implementation", "design", "system", 
                        "architecture", "features", "functionality", "our idea", "we propose",
                        "methodology", "technology", "platform", "application", "tool"]
    
    lines = text.split('\n')
    current_section = None
    problem_lines = []
    solution_lines = []
    
    # First pass: look for explicit section headers
    for i, line in enumerate(lines):
        line_lower = line.lower().strip()
        
        # Skip very short lines (likely headers or noise)
        if len(line_lower) < 5:
            continue
        
        # Check if line is likely a section header (short line with keywords)
        is_problem_header = any(keyword in line_lower for keyword in problem_keywords) and len(line) < 100
        is_solution_header = any(keyword in line_lower for keyword in solution_keywords) and len(line) < 100
        
        if is_problem_header and not is_solution_header:
            current_section = "problem"
            continue
        elif is_solution_header and not is_problem_header:
            current_section = "solution"
            continue
        
        # Accumulate lines based on current section
        if current_section == "problem" and line.strip():
            problem_lines.append(line)
        elif current_section == "solution" and line.strip():
            solution_lines.append(line)
    
    # Second pass: if no clear sections found, analyze by keyword density
    if not problem_lines and not solution_lines:
        for line in lines:
            if len(line.strip()) < 10:
                continue
            
            line_lower = line.lower()
            problem_score = sum(1 for kw in problem_keywords if kw in line_lower)
            solution_score = sum(1 for kw in solution_keywords if kw in line_lower)
            
            # Classify line based on keyword density
            if problem_score > solution_score and problem_score > 0:
                problem_lines.append(line)
            elif solution_score > problem_score and solution_score > 0:
                solution_lines.append(line)
            elif solution_score == problem_score and solution_score > 0:
                # Ambiguous - add to both
                problem_lines.append(line)
                solution_lines.append(line)
    
    problem = ' '.join(problem_lines).strip()
    solution = ' '.join(solution_lines).strip()
    
    # Third pass: if still nothing found, do intelligent split
    if not problem and not solution:
        # Look for any substantive content
        substantial_lines = [l for l in lines if len(l.strip()) > 20]
        
        if substantial_lines:
            # First third likely contains problem/background
            # Rest likely contains solution
            split_point = len(substantial_lines) // 3
            problem = ' '.join(substantial_lines[:split_point]).strip()
            solution = ' '.join(substantial_lines[split_point:]).strip()
        else:
            # Last resort: just split the raw text
            mid_point = len(lines) // 2
            problem = ' '.join(lines[:mid_point]).strip()
            solution = ' '.join(lines[mid_point:]).strip()
    
    # Limit length but keep substantial content
    if len(problem) > 2000:
        problem = problem[:2000] + "..."
    if len(solution) > 3000:
        solution = solution[:3000] + "..."
    
    return {
        "problem_statement": problem,
        "solution": solution,
        "extraction_method": "heuristic"
    }


def process_pdf_for_evaluation(pdf_file, use_llm=True):
    """
    Complete pipeline: Extract text from PDF, identify problem and solution.
    
    Args:
        pdf_file: PDF file path or file-like object
        use_llm: Whether to use LLM for extraction
    
    Returns:
        dict with problem_statement, solution, and metadata
    """
    # Step 1: Extract raw text
    raw_text = extract_pdf_text(pdf_file)
    
    if not raw_text:
        return {
            "problem_statement": "",
            "solution": "",
            "error": "Failed to extract text from PDF"
        }
    
    # Step 2: Extract structured content
    result = extract_problem_and_solution(raw_text, use_llm=use_llm)
    result["raw_text_length"] = len(raw_text)
    result["raw_text_preview"] = raw_text[:500] + "..." if len(raw_text) > 500 else raw_text
    
    return result
