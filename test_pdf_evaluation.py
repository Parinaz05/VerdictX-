"""
Simple test and demonstration of PDF evaluation functionality.

This creates a sample text file that simulates PDF content and tests the extraction.
"""

from pdf_service import extract_problem_and_solution, _simple_extraction
from evaluation_pipeline import EvaluationPipeline
import json


# Sample text that might come from a PDF
SAMPLE_PDF_TEXT = """
Hackathon Project Proposal
Team: Innovation Squad
Date: February 2026

Problem Statement

Small businesses struggle with managing their social media presence across multiple platforms. 
They face several challenges:
- Limited time and resources to create consistent content
- Difficulty tracking engagement metrics across different platforms
- Lack of expertise in social media marketing strategies
- No centralized dashboard to manage all platforms
This results in inconsistent branding, missed opportunities for customer engagement, and lower ROI 
on marketing efforts. According to recent surveys, 73% of small businesses cite social media 
management as their biggest marketing challenge.

Solution

We propose SocialHub, an AI-powered social media management platform specifically designed for 
small businesses with the following features:

1. Unified Dashboard
   - Single interface to manage Facebook, Instagram, Twitter, LinkedIn, and TikTok
   - Real-time analytics and engagement metrics
   - Centralized content calendar

2. AI Content Assistant
   - Automated content suggestions based on business type and audience
   - Image and caption generation using GPT-4 and DALL-E
   - Optimal posting time recommendations based on audience behavior
   - Hashtag optimization

3. Smart Scheduling
   - Bulk upload and schedule posts across all platforms
   - Auto-posting during peak engagement times
   - Content recycling for evergreen posts

4. Analytics Dashboard
   - Unified reporting across all platforms
   - ROI tracking and conversion metrics
   - Competitor analysis and benchmarking
   - Audience demographic insights

Technical Implementation:
- Frontend: React.js with Material-UI
- Backend: Node.js with Express
- Database: MongoDB for user data, Redis for caching
- AI Integration: OpenAI API for content generation
- OAuth 2.0 for social media platform integrations
- AWS hosting with CloudFront CDN

Revenue Model:
- Freemium tier: Up to 3 social accounts, basic features
- Pro tier: $29/month for unlimited accounts and AI features
- Enterprise tier: $99/month with white-label options and priority support

The solution directly addresses the time constraint problem by automating 70% of routine tasks,
provides expertise through AI recommendations, and consolidates everything into one platform.
We have a working prototype deployed at socialhub-demo.com with 50 beta users.

Market validation shows strong demand with 500+ businesses on our waitlist. Our solution
is scalable using cloud infrastructure and can support 10,000+ concurrent users.
"""


def test_llm_extraction():
    """Test LLM-based extraction (requires Ollama running)."""
    print("=" * 80)
    print("Testing LLM-based extraction from sample PDF text")
    print("=" * 80)
    print()
    
    result = extract_problem_and_solution(SAMPLE_PDF_TEXT, use_llm=True)
    
    print("Extraction Method:", result.get('extraction_method', 'unknown'))
    print()
    print("Problem Statement:")
    print("-" * 80)
    print(result.get('problem_statement', 'N/A'))
    print()
    print("Solution:")
    print("-" * 80)
    print(result.get('solution', 'N/A'))
    print()
    
    return result


def test_simple_extraction():
    """Test heuristic-based extraction (no LLM required)."""
    print("=" * 80)
    print("Testing heuristic extraction from sample PDF text")
    print("=" * 80)
    print()
    
    result = _simple_extraction(SAMPLE_PDF_TEXT)
    
    print("Extraction Method:", result.get('extraction_method', 'unknown'))
    print()
    print("Problem Statement:")
    print("-" * 80)
    print(result.get('problem_statement', 'N/A'))
    print()
    print("Solution:")
    print("-" * 80)
    print(result.get('solution', 'N/A'))
    print()
    
    return result


def test_full_evaluation():
    """Test complete evaluation pipeline with extracted content."""
    print("=" * 80)
    print("Testing full evaluation pipeline")
    print("=" * 80)
    print()
    
    # First extract problem and solution
    print("Step 1: Extracting problem and solution...")
    extraction = extract_problem_and_solution(SAMPLE_PDF_TEXT, use_llm=False)  # Use heuristic for faster testing
    
    problem = extraction.get('problem_statement', '')
    solution = extraction.get('solution', '')
    
    if not problem or not solution:
        print("ERROR: Failed to extract problem or solution")
        return
    
    print(f"✓ Extracted {len(problem)} chars for problem")
    print(f"✓ Extracted {len(solution)} chars for solution")
    print()
    
    # Run evaluation
    print("Step 2: Running evaluation pipeline...")
    pipeline = EvaluationPipeline()
    
    try:
        result = pipeline.evaluate_and_persist(
            project_name="SocialHub",
            team_name="Innovation Squad",
            problem=problem,
            solution=solution
        )
        
        print()
        print("=" * 80)
        print("EVALUATION RESULTS")
        print("=" * 80)
        print()
        print(f"Final Score: {result['final_score']:.2f}/10")
        print()
        
        print("Component Scores:")
        scores = result.get('scores', {})
        for criterion, score in scores.items():
            if isinstance(score, (int, float)):
                print(f"  {criterion.capitalize():15s}: {score:.2f}/10")
        
        print()
        print(f"Most Similar Project: {result.get('similar_to', 'N/A')}")
        print(f"Similarity Score: {result.get('similarity_score', 0):.3f}")
        
        if result.get('rule_deductions'):
            print()
            print("Rule Deductions:")
            for deduction in result['rule_deductions']:
                print(f"  - {deduction}")
        
        if result.get('ethical_flags'):
            print()
            print("Ethical Flags:")
            for flag in result['ethical_flags']:
                print(f"  - {flag}")
        
        print()
        print("Improvement Plan:")
        for item in result.get('improvement_plan', []):
            print(f"  - {item}")
        
        print()
        print("=" * 80)
        
        # Save results
        output_file = "test_evaluation_results.json"
        with open(output_file, 'w') as f:
            # Convert for JSON serialization
            json_safe_result = {
                'final_score': result['final_score'],
                'scores': result['scores'],
                'similar_to': result.get('similar_to'),
                'similarity_score': result.get('similarity_score'),
                'rule_deductions': result.get('rule_deductions', []),
                'ethical_flags': result.get('ethical_flags', []),
                'improvement_plan': result.get('improvement_plan', [])
            }
            json.dump(json_safe_result, f, indent=2)
        
        print(f"Results saved to: {output_file}")
        print()
        return result
        
    except Exception as e:
        print(f"ERROR during evaluation: {e}")
        import traceback
        traceback.print_exc()
        return None


def run_all_tests():
    """Run all test scenarios."""
    print("\n" + "=" * 80)
    print("PDF EVALUATION SYSTEM - TEST SUITE")
    print("=" * 80)
    print()
    
    # Test 1: Simple extraction (always works)
    print("\n### TEST 1: Heuristic Extraction ###\n")
    simple_result = test_simple_extraction()
    
    # Test 2: LLM extraction (requires Ollama)
    print("\n### TEST 2: LLM Extraction (requires Ollama running) ###\n")
    try:
        llm_result = test_llm_extraction()
    except Exception as e:
        print(f"LLM extraction failed (this is OK if Ollama is not running): {e}")
        llm_result = None
    
    # Test 3: Full evaluation pipeline
    print("\n### TEST 3: Complete Evaluation Pipeline ###\n")
    eval_result = test_full_evaluation()
    
    print("\n" + "=" * 80)
    print("TEST SUITE COMPLETE")
    print("=" * 80)
    
    return {
        'simple_extraction': simple_result,
        'llm_extraction': llm_result,
        'evaluation': eval_result
    }


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--simple":
            test_simple_extraction()
        elif sys.argv[1] == "--llm":
            test_llm_extraction()
        elif sys.argv[1] == "--eval":
            test_full_evaluation()
        else:
            print("Usage:")
            print("  python test_pdf_evaluation.py          # Run all tests")
            print("  python test_pdf_evaluation.py --simple # Test simple extraction only")
            print("  python test_pdf_evaluation.py --llm    # Test LLM extraction only")
            print("  python test_pdf_evaluation.py --eval   # Test full evaluation only")
    else:
        run_all_tests()
