"""
PDF Evaluation Script - Complete pipeline for evaluating projects from PDF files.

This script demonstrates:
1. Reading PDF files
2. Extracting problem statements and solutions using LLM
3. Running complete evaluation pipeline
4. Persisting results to database
"""

import sys
import os
import json
from datetime import datetime
from pathlib import Path

from pdf_service import process_pdf_for_evaluation, extract_pdf_text
from evaluation_pipeline import EvaluationPipeline
from database import HackathonDatabase
from embedding_services import EmbeddingService
from scorer import ProjectScorer


def evaluate_pdf(
    pdf_path: str,
    project_name: str = None,
    team_name: str = None,
    use_llm_extraction=True,
    verbose=True
):
    """
    Evaluate a hackathon project from a PDF file.
    
    Args:
        pdf_path: Path to the PDF file
        project_name: Optional project name (will be auto-generated if not provided)
        team_name: Optional team name (will be auto-generated if not provided)
        use_llm_extraction: Whether to use LLM for intelligent extraction
        verbose: Whether to print detailed progress
    
    Returns:
        dict: Evaluation results
    """
    
    if verbose:
        print("=" * 80)
        print("PDF EVALUATION PIPELINE")
        print("=" * 80)
        print(f"PDF File: {pdf_path}")
        print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
    
    # Step 1: Check if file exists
    if not os.path.exists(pdf_path):
        return {"error": f"PDF file not found: {pdf_path}"}
    
    # Generate names if not provided
    if not project_name:
        project_name = f"Project_{Path(pdf_path).stem}"
    if not team_name:
        team_name = f"Team_{Path(pdf_path).stem}"
    
    if verbose:
        print(f"Project Name: {project_name}")
        print(f"Team Name: {team_name}")
        print()
    
    # Step 2: Extract problem and solution from PDF
    if verbose:
        print("Step 1: Extracting content from PDF...")
        print("-" * 80)
    
    extraction_result = process_pdf_for_evaluation(pdf_path, use_llm=use_llm_extraction)
    
    if "error" in extraction_result:
        return {"error": extraction_result["error"]}
    
    problem_statement = extraction_result.get("problem_statement", "")
    solution = extraction_result.get("solution", "")
    extraction_method = extraction_result.get("extraction_method", "unknown")
    
    if verbose:
        print(f"Extraction Method: {extraction_method}")
        print(f"Raw Text Length: {extraction_result.get('raw_text_length', 0)} characters")
        print()
        print("Extracted Problem Statement:")
        print(problem_statement[:300] + "..." if len(problem_statement) > 300 else problem_statement)
        print()
        print("Extracted Solution:")
        print(solution[:300] + "..." if len(solution) > 300 else solution)
        print()
    
    if not problem_statement or not solution:
        return {
            "error": "Failed to extract problem statement or solution from PDF",
            "extraction_result": extraction_result
        }
    
    # Step 3: Run evaluation pipeline
    if verbose:
        print("Step 2: Running evaluation pipeline...")
        print("-" * 80)
    
    pipeline = EvaluationPipeline()
    
    try:
        evaluation_result = pipeline.evaluate_and_persist(
            project_name=project_name,
            team_name=team_name,
            problem=problem_statement,
            solution=solution
        )
        
        if verbose:
            print()
            print("EVALUATION RESULTS")
            print("=" * 80)
            print(f"Final Score: {evaluation_result['final_score']:.2f}/10")
            print()
            
            print("Component Scores:")
            scores = evaluation_result.get('scores', {})
            for criterion, score in scores.items():
                print(f"  {criterion.capitalize():20s}: {score:.2f}")
            
            print()
            print(f"Most Similar Project: {evaluation_result.get('similar_to', 'N/A')}")
            print(f"Similarity Score: {evaluation_result.get('similarity_score', 0):.3f}")
            
            print()
            if evaluation_result.get('rule_deductions'):
                print("Rule Deductions:")
                for deduction in evaluation_result['rule_deductions']:
                    print(f"  - {deduction}")
            
            print()
            if evaluation_result.get('ethical_flags'):
                print("Ethical Flags:")
                for flag in evaluation_result['ethical_flags']:
                    print(f"  - {flag}")
            
            print()
            print("LLM Feedback:")
            llm_reasoning = evaluation_result.get('llm_reasoning', {})
            print()
            print("Strengths:")
            print(llm_reasoning.get('aggregated_strengths', 'N/A'))
            print()
            print("Weaknesses:")
            print(llm_reasoning.get('aggregated_weaknesses', 'N/A'))
            print()
            print("Improvements:")
            print(llm_reasoning.get('aggregated_improvements', 'N/A'))
            print()
            print("=" * 80)
        
        return {
            "success": True,
            "project_name": project_name,
            "team_name": team_name,
            "extraction_result": extraction_result,
            "evaluation_result": evaluation_result
        }
    
    except Exception as e:
        if verbose:
            print(f"ERROR during evaluation: {e}")
        return {
            "error": f"Evaluation failed: {str(e)}",
            "extraction_result": extraction_result
        }


def batch_evaluate_pdfs(pdf_directory: str, use_llm_extraction=True, verbose=True):
    """
    Evaluate all PDF files in a directory.
    
    Args:
        pdf_directory: Path to directory containing PDF files
        use_llm_extraction: Whether to use LLM for extraction
        verbose: Whether to print progress
    
    Returns:
        list: Results for each PDF
    """
    
    if not os.path.isdir(pdf_directory):
        print(f"Error: {pdf_directory} is not a valid directory")
        return []
    
    pdf_files = list(Path(pdf_directory).glob("*.pdf"))
    
    if not pdf_files:
        print(f"No PDF files found in {pdf_directory}")
        return []
    
    print(f"\nFound {len(pdf_files)} PDF files to evaluate")
    print("=" * 80)
    
    results = []
    
    for idx, pdf_path in enumerate(pdf_files, 1):
        print(f"\n[{idx}/{len(pdf_files)}] Processing: {pdf_path.name}")
        print("-" * 80)
        
        result = evaluate_pdf(
            str(pdf_path),
            use_llm_extraction=use_llm_extraction,
            verbose=verbose
        )
        
        results.append({
            "file": pdf_path.name,
            "result": result
        })
    
    print("\n" + "=" * 80)
    print("BATCH EVALUATION COMPLETE")
    print("=" * 80)
    
    # Summary
    successful = sum(1 for r in results if r["result"].get("success"))
    failed = len(results) - successful
    
    print(f"Total PDFs: {len(results)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    
    if successful > 0:
        print("\nSuccessfully evaluated projects:")
        for r in results:
            if r["result"].get("success"):
                eval_res = r["result"]["evaluation_result"]
                print(f"  - {r['file']:40s} Score: {eval_res['final_score']:.2f}/10")
    
    return results


def main():
    """Main entry point for command-line usage."""
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  Single PDF:  python pdf_evaluator.py <pdf_file> [project_name] [team_name]")
        print("  Batch mode:  python pdf_evaluator.py --batch <directory>")
        print()
        print("Examples:")
        print("  python pdf_evaluator.py project.pdf")
        print("  python pdf_evaluator.py project.pdf 'My Project' 'Team Alpha'")
        print("  python pdf_evaluator.py --batch ./pdfs/")
        return
    
    # Batch mode
    if sys.argv[1] == "--batch":
        if len(sys.argv) < 3:
            print("Error: Please specify directory for batch processing")
            print("Example: python pdf_evaluator.py --batch ./pdfs/")
            return
        
        batch_evaluate_pdfs(sys.argv[2])
        return
    
    # Single file mode
    pdf_path = sys.argv[1]
    project_name = sys.argv[2] if len(sys.argv) > 2 else None
    team_name = sys.argv[3] if len(sys.argv) > 3 else None
    
    result = evaluate_pdf(pdf_path, project_name, team_name)
    
    # Save detailed results to JSON file
    output_file = f"evaluation_result_{Path(pdf_path).stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    
    with open(output_file, 'w') as f:
        json.dump(result, f, indent=2)
    
    print(f"\nDetailed results saved to: {output_file}")


if __name__ == "__main__":
    main()
