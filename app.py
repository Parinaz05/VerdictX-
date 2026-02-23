import streamlit as st
from datetime import datetime
import numpy as np
import pandas as pd
import streamlit.components.v1 as components

from embedding_services import EmbeddingService
from scorer import ProjectScorer
from database import HackathonDatabase
from pdf_service import extract_pdf_text
from rule_engine import RuleEngine
from bias_checker import BiasChecker

st.set_page_config(page_title="AI Judge Assistant", layout="wide")

CSS = """
:root{
    --bg: #0b1120;
    --card: #111827;
    --text: #e5e7eb;
    --muted: #9ca3af;
    --accent: #7c3aed;
    --accent-2: #9333ea;
}

/* Background */
html, body {
    background: linear-gradient(180deg,#0b1120,#0f172a) !important;
    color: var(--text) !important;
}

/* Constrain main width */
.main-container {
    max-width: 1000px;
    margin: auto;
}

/* Header */
.header {
    position: fixed;
    top: 0; left: 0; right: 0;
    height: 70px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(90deg,#6d28d9,#9333ea,#c084fc);
    z-index: 999;
    box-shadow: 0 8px 30px rgba(0,0,0,0.4);
}

.header-title {
    font-size: 25px;
    font-weight: 700;
}

.header-sub {
    font-size: 15px;
    opacity: 0.9;
}

/* Push content below fixed header */
div[data-testid="stAppViewContainer"] {
    padding-top: 90px !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #0f172a !important;
}

section[data-testid="stSidebar"] button {
    border-radius: 8px !important;
    height: 44px !important;
    font-weight: 500 !important;
}

/* Card */
.card {
    background: var(--card);
    padding: 28px;
    border-radius: 14px;
    box-shadow: 0 15px 40px rgba(0,0,0,0.35);
    margin-bottom: 30px;
}

/* Primary button */
button[kind="primary"] {
    background: linear-gradient(90deg,#7c3aed,#9333ea) !important;
    border-radius: 8px !important;
    height: 44px !important;
}
"""

st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)

# Header (fixed)
st.markdown("""
<div class="header">
  <div style="text-align:center;">
    <div class="header-title">VerdictX</div>
    <div class="header-sub">AI Idea Evaluation</div>
  </div>
</div>
""", unsafe_allow_html=True)

db = HackathonDatabase()
embedder = EmbeddingService()
scorer = ProjectScorer()
rule_engine = RuleEngine()
bias_checker = BiasChecker()


def safe_rerun():
    """Attempt to rerun the Streamlit script; if the API is unavailable, reload page via JS."""
    try:
        st.experimental_rerun()
    except Exception:
        # Fallback: reload the browser page
        try:
            components.html("<script>window.location.reload()</script>", height=0)
        except Exception:
            pass

# Sidebar navigation
# Custom sidebar navigation: top-aligned interactive buttons with highlight
pages = ["Submit Project", "Rankings & Comparison", "Individual Reports", "Summary Report"]

# Ensure session state holds current page
if "page" not in st.session_state:
    st.session_state.page = pages[0]

# Sidebar title
st.sidebar.markdown("<div style='font-size:24px;font-weight:700;margin-bottom:8px'>Navigation</div>", unsafe_allow_html=True)

# Align sidebar items to top using inline CSS tweak
st.sidebar.markdown(
    "<style>section[data-testid='stSidebar'] > div {display:flex; flex-direction:column; align-items:stretch; justify-content:flex-start;}</style>",
    unsafe_allow_html=True,
)

# Render buttons
for p in pages:
    is_active = st.session_state.page == p
    label = f"▶ {p}" if is_active else p
    # Using buttons to change page; key ensures uniqueness
    if st.sidebar.button(label, key=f"nav_{p}"):
        st.session_state.page = p

# expose `page` variable used by the rest of the app
page = st.session_state.page

# ============================================================================
# PAGE 1: SUBMIT PROJECT (Original Functionality)
# ============================================================================
if page == "Submit Project":
    st.title("AI Judge Assistant - Submit Project")
    
    # Initialize session state for PDF extraction
    if 'pdf_extracted' not in st.session_state:
        st.session_state.pdf_extracted = False
    if 'extracted_problem' not in st.session_state:
        st.session_state.extracted_problem = ""
    if 'extracted_solution' not in st.session_state:
        st.session_state.extracted_solution = ""
    if 'extraction_method' not in st.session_state:
        st.session_state.extraction_method = ""
    
    project_name = st.text_input("Project Name")
    team_name = st.text_input("Team Name")
    
    # PDF Upload Section
    st.subheader("📄 Upload Project PDF")
    uploaded_pdf = st.file_uploader("Upload complete project PDF (we'll extract problem & solution automatically)", type=["pdf"])
    
    if uploaded_pdf and not st.session_state.pdf_extracted:
        if st.button("🔍 Extract Information from PDF", type="primary"):
            with st.spinner("Analyzing PDF and extracting information... This may take a few seconds."):
                from pdf_service import process_pdf_for_evaluation
                
                extraction_result = process_pdf_for_evaluation(uploaded_pdf, use_llm=True)
                
                if "error" in extraction_result:
                    st.error(f"Failed to extract: {extraction_result['error']}")
                else:
                    st.session_state.extracted_problem = extraction_result.get("problem_statement", "")
                    st.session_state.extracted_solution = extraction_result.get("solution", "")
                    st.session_state.extraction_method = extraction_result.get("extraction_method", "unknown")
                    st.session_state.pdf_extracted = True
                    st.rerun()
    
    # Show extracted content in an editable dialog
    if st.session_state.pdf_extracted:
        st.success(f"✅ Information extracted successfully using {st.session_state.extraction_method} method!")
        
        st.info("📋 **Please review the extracted information below and edit if needed before evaluation:**")
        
        with st.container():
            st.markdown("---")
            problem = st.text_area(
                "Problem Statement (extracted from PDF - you can edit)",
                value=st.session_state.extracted_problem,
                height=150,
                key="problem_from_pdf"
            )
            
            solution_text = st.text_area(
                "Solution Description (extracted from PDF - you can edit)",
                value=st.session_state.extracted_solution,
                height=200,
                key="solution_from_pdf"
            )
            st.markdown("---")
            
            col1, col2 = st.columns([1, 4])
            with col1:
                if st.button("🔄 Reset & Upload Different PDF"):
                    st.session_state.pdf_extracted = False
                    st.session_state.extracted_problem = ""
                    st.session_state.extracted_solution = ""
                    st.rerun()
    else:
        # Manual input section (if no PDF uploaded)
        st.subheader("✍️ Or Enter Manually")
        problem = st.text_area("Problem Statement", height=150)
        solution_text = st.text_area("Solution Description", height=200)
    
    # Evaluation button (always visible)
    st.markdown("---")
    if st.button("⚡ Evaluate Project", type="primary", disabled=not (project_name and team_name and problem and solution_text)):
    
        if not project_name or not team_name or not problem or not solution_text:
            st.error("Please fill all fields.")
            st.stop()
    
        with st.spinner("Evaluating project..."):
    
            combined_text = problem + " " + solution_text
    
            # Generate embedding (kept for storage)
            new_embedding = embedder.generate_embedding(combined_text)

            # Compute similarity penalty/details using texts
            penalty, sim_details = embedder.calculate_similarity_penalty(problem, solution_text)
            similarity_score = sim_details.get("combined_similarity", 0.0)
            similar_project = sim_details.get("most_similar_project")

            # Multi-judge LLM scoring (pass similarity_score so the scorer can compute uniqueness)
            scorer_res = scorer.score_project_multi_judge(problem, solution_text, similarity_penalty=similarity_score)

            # Detect LLM/network errors returned as raw markers; if present, compute a deterministic fallback
            llm_errors = []
            for jr in scorer_res.get("judge_results", []):
                raw = jr.get("result", {}).get("raw_output") or ""
                if isinstance(raw, str) and raw.startswith("__ERROR__"):
                    llm_errors.append(raw)

            if llm_errors:
                # Log visible message but continue with fallback scoring
                st.warning("LLM unavailable or returned invalid output. Using deterministic fallback scoring.")

                # Analyze with rule engine and bias checker
                rules = rule_engine.analyze(problem, solution_text)
                ethics = bias_checker.analyze(problem + " \n" + solution_text)

                # Basic heuristics for fallback averaged scores
                novelty_score = 1.0 - similarity_score

                # technical depth: penalize if implementation details missing
                impl_missing = any('implementation' in d.lower() or 'no implementation' in d.lower() for d in rules.get('rule_deductions', []))
                technical = 3.0 if impl_missing else 7.0

                # feasibility uses rule_score
                feasibility = float(rules.get('rule_score', 5.0))

                # innovation from novelty
                innovation = max(0.0, min(10.0, novelty_score * 10.0))

                # impact blends rule_score + ethics
                impact = (feasibility * 0.5) + (ethics.get('ethics_score', 5.0) * 0.5)

                # scalability: if deduction exists, low
                scalability = 3.0 if any('scalability' in d.lower() for d in rules.get('rule_deductions', [])) else 7.0

                # relevance: basic heuristic based on problem length
                relevance = 2.0 + min(8.0, max(0.0, len(problem) / 200.0))

                averaged = {
                    'relevance_score': round(relevance, 2),
                    'feasibility_score': round(feasibility, 2),
                    'innovation_score': round(innovation, 2),
                    'impact_score': round(min(10.0, impact), 2),
                    'scalability_score': round(scalability, 2),
                    'technical_depth_score': round(technical, 2)
                }

                # Compute a fallback LLM overall using the same weighting
                uniqueness = averaged.get('innovation_score', 0) * (1 - similarity_score)
                overall = (
                    averaged.get('relevance_score', 0) * 0.2 +
                    averaged.get('feasibility_score', 0) * 0.2 +
                    uniqueness * 0.2 +
                    averaged.get('impact_score', 0) * 0.2 +
                    averaged.get('scalability_score', 0) * 0.1 +
                    averaged.get('technical_depth_score', 0) * 0.1
                )

                # Build synthetic scorer_res so downstream UI uses same structure
                scorer_res = {
                    'judge_results': [],
                    'averaged_scores': averaged,
                    'llm_overall': round(overall, 2),
                    'aggregated_strengths': 'Fallback strengths based on rule analysis',
                    'aggregated_weaknesses': 'Fallback weaknesses based on rule analysis',
                    'aggregated_improvements': 'Provide implementation details, clarify scalability and revenue model',
                    'fallback_used': True,
                    'fallback_reason': llm_errors[0]
                }

            else:
                # Build a result dict compatible with previous UI/db expectations
                averaged = scorer_res.get("averaged_scores", {})
                uniqueness = averaged.get("innovation_score", 0) * (1 - similarity_score)
                overall = scorer_res.get("llm_overall", 0.0)

            result = {
                "relevance_score": averaged.get("relevance_score", 0),
                "feasibility_score": averaged.get("feasibility_score", 0),
                "innovation_score": averaged.get("innovation_score", 0),
                "impact_score": averaged.get("impact_score", 0),
                "scalability_score": averaged.get("scalability_score", 0),
                "technical_depth_score": averaged.get("technical_depth_score", 0),
                "uniqueness_score": round(uniqueness, 2),
                "overall_score": round(overall, 2),
                "strengths": scorer_res.get("aggregated_strengths", ""),
                "weaknesses": scorer_res.get("aggregated_weaknesses", ""),
                "improvements": scorer_res.get("aggregated_improvements", "")
            }

            submission_date = datetime.now().strftime("%Y-%m-%d")

            project_id = db.add_project(
                project_name,
                team_name,
                problem,
                solution_text,
                submission_date
            )

            db.save_embedding(project_id, new_embedding)
            db.save_scores(project_id, result, similar_project, similarity_score)
    
        # Reset PDF extraction state after successful evaluation
        if st.session_state.pdf_extracted:
            st.session_state.pdf_extracted = False
            st.session_state.extracted_problem = ""
            st.session_state.extracted_solution = ""
        
        st.success(f"Project '{project_name}' evaluated successfully!")
        
        # ===== New evaluation report structure =====
        st.subheader("Evaluation Report")

        # Top metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Overall Score", f"{result.get('overall_score', 0):.2f}/10")
        with col2:
            st.metric("Uniqueness Score", f"{result.get('uniqueness_score', 0):.2f}/10")
        with col3:
            similarity_label = similar_project or "N/A"
            similarity_val = sim_details.get("combined_similarity") if sim_details else 0.0
            derivative = similarity_val >= 0.85
            st.write(f"**Most similar project:** {similarity_label} (score: {similarity_val:.3f})")
            if derivative:
                st.warning("This idea appears derivative (similarity >= 0.85)")

        # Per-judge matrices: rows=criteria, cols=judges
        judge_results = scorer_res.get("judge_results", []) if 'scorer_res' in locals() else []
        criteria_keys = [
            ("relevance_score", "Relevance"),
            ("feasibility_score", "Feasibility"),
            ("innovation_score", "Innovation"),
            ("impact_score", "Impact"),
            ("scalability_score", "Scalability"),
            ("technical_depth_score", "Technical Depth")
        ]

        if judge_results:
            judges = [jr["judge"] for jr in judge_results]
            matrix = pd.DataFrame(index=[d[1] for d in criteria_keys], columns=judges)
            for jr in judge_results:
                jname = jr["judge"]
                r = jr["result"]
                for key, label in criteria_keys:
                    matrix.at[label, jname] = float(r.get(key, 0))

            st.subheader("Judge-by-Criterion Matrix")
            st.dataframe(matrix.fillna(0).astype(float))

            # Also show per-judge textual feedback
            for jr in judge_results:
                with st.expander(f"{jr['judge']} — Feedback"):
                    res = jr.get("result", {})
                    st.write("**Scores:**")
                    scores_tbl = {k: v for k, v in res.items() if k.endswith("_score")}
                    st.json(scores_tbl)
                    st.write("**Strengths:**")
                    st.write(res.get("strengths", "N/A"))
                    st.write("**Weaknesses:**")
                    st.write(res.get("weaknesses", "N/A"))
                    st.write("**Improvements:**")
                    st.write(res.get("improvements", "N/A"))

        # Aggregated chart (averaged scores)
        st.subheader("Aggregated Scores")
        agg_scores = {
            "Relevance": result.get("relevance_score", 0),
            "Feasibility": result.get("feasibility_score", 0),
            "Innovation": result.get("innovation_score", 0),
            "Impact": result.get("impact_score", 0),
            "Scalability": result.get("scalability_score", 0),
            "Technical Depth": result.get("technical_depth_score", 0)
        }
        agg_df = pd.DataFrame(list(agg_scores.items()), columns=["Criterion", "Score"]).set_index("Criterion")
        st.bar_chart(agg_df)

        # Similarity matrices and top-similar projects (from embedding service)
        if sim_details and sim_details.get("all_similarities"):
            st.subheader("Nearest Projects (by combined similarity)")
            sim_df = pd.DataFrame(sim_details.get("all_similarities"))
            top_n = sim_df.head(10).copy()
            top_n.index = range(1, len(top_n) + 1)
            st.dataframe(top_n[['project_name', 'problem_similarity', 'solution_similarity', 'combined_similarity']], use_container_width=True)
            chart_df = top_n[['project_name', 'combined_similarity']].set_index('project_name')
            st.bar_chart(chart_df)
            csv = sim_df.to_csv(index=False)
            st.download_button("Download full similarity matrix (CSV)", data=csv, file_name=f"similarity_matrix_{project_name}.csv")

# ============================================================================
# PAGE 2: RANKINGS & COMPARISON
# ============================================================================
elif page == "Rankings & Comparison":
    st.title("🏆 Team Rankings & Comparison")
    
    projects = db.get_all_projects()
    
    if not projects or len(projects) == 0:
        st.warning("No projects submitted yet. Submit projects from the 'Submit Project' page.")
    else:
        st.subheader("🥇 Overall Leaderboard")
        
        leaderboard_data = []
        for idx, proj in enumerate(projects):
            if proj["overall_score"] is not None:
                leaderboard_data.append({
                    "Rank": idx + 1,
                    "Team Name": proj["team_name"],
                    "Project Name": proj["project_name"],
                    "Overall Score": round(proj["overall_score"], 2),
                    "Relevance": round(proj["relevance_score"], 2) if proj["relevance_score"] else 0,
                    "Feasibility": round(proj["feasibility_score"], 2) if proj["feasibility_score"] else 0,
                    "Innovation": round(proj["innovation_score"], 2) if proj["innovation_score"] else 0,
                    "Impact": round(proj["impact_score"], 2) if proj["impact_score"] else 0,
                    "Submission Date": proj["submission_date"]
                })
        
        if leaderboard_data:
            df = pd.DataFrame(leaderboard_data)
            
            # Highlight top 3
            def highlight_top3(row):
                if row["Rank"] == 1:
                    return ['background-color: #FFD700'] * len(row)  # Gold
                elif row["Rank"] == 2:
                    return ['background-color: #C0C0C0'] * len(row)  # Silver
                elif row["Rank"] == 3:
                    return ['background-color: #CD7F32'] * len(row)  # Bronze
                return [''] * len(row)
            
            st.dataframe(df.style.apply(highlight_top3, axis=1), use_container_width=True, hide_index=True)
            
            st.subheader("Score Comparison Chart")
            
            chart_df = df[["Team Name", "Relevance", "Feasibility", "Innovation", "Impact"]].set_index("Team Name")
            st.bar_chart(chart_df)
            
            st.subheader("🔍 Detailed Team Comparison")
            
            teams = df["Team Name"].tolist()
            selected_teams = st.multiselect("Select teams to compare (max 5):", teams, max_selections=5)
            
            if selected_teams:
                comparison_data = df[df["Team Name"].isin(selected_teams)]
                
                st.write("**Radar Chart Comparison**")
                
                radar_df = comparison_data[["Team Name", "Relevance", "Feasibility", "Innovation", "Impact", "Overall Score"]].set_index("Team Name")
                st.line_chart(radar_df.T)
                
                st.write("**Detailed Comparison Table**")
                st.dataframe(comparison_data, use_container_width=True, hide_index=True)
        else:
            st.warning("No scored projects available yet.")

# ============================================================================
# PAGE 3: INDIVIDUAL REPORTS
# ============================================================================
elif page == "Individual Reports":
    st.title("Individual Team Reports")
    
    teams = db.get_all_teams()
    
    if not teams:
        st.warning("No teams found. Submit projects first.")
    else:
        selected_team = st.selectbox("Select a team to view their report:", teams)
        
        if selected_team:
            projects = db.get_all_projects()
            team_projects = [p for p in projects if p["team_name"] == selected_team]
            
            if team_projects:
                for proj in team_projects:
                    st.subheader(f"{proj['project_name']}")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write("**Team:**", proj["team_name"])
                        st.write("**Submission Date:**", proj["submission_date"])
                        if proj["overall_score"]:
                            st.metric("Overall Score", f"{proj['overall_score']:.2f}/10")
                        # Deletion flow: two-step confirm to avoid accidents
                        confirm_key = f"confirm_delete_{proj['id']}"
                        if confirm_key not in st.session_state:
                            st.session_state[confirm_key] = False

                        if st.button("Delete Project", key=f"delete_btn_{proj['id']}"):
                            st.session_state[confirm_key] = True

                        if st.session_state.get(confirm_key):
                            st.warning("Are you sure you want to delete this project? This action cannot be undone.")
                            if st.button("Confirm Delete", key=f"confirm_delete_btn_{proj['id']}"):
                                db.delete_project(proj['id'])
                                st.session_state['deleted_project_id'] = proj['id']
                                st.success("Project deleted.")
                            if st.button("Cancel", key=f"cancel_delete_btn_{proj['id']}"):
                                st.session_state[confirm_key] = False
                    
                    with col2:
                        if proj["similar_project"]:
                            st.write("**Most Similar Project:**", proj["similar_project"])
                            st.write("**Similarity Score:**", f"{proj['similarity_score']:.3f}" if proj["similarity_score"] else "N/A")
                    
                    with st.expander("Problem Statement"):
                        st.write(proj["problem"])
                    
                    with st.expander("Solution"):
                        st.write(proj["solution"])
                    
                    if proj["overall_score"]:
                        st.write("**Detailed Scores:**")
                        
                        scores_cols = st.columns(6)
                        scores_cols[0].metric("Relevance", f"{proj['relevance_score']:.1f}")
                        scores_cols[1].metric("Feasibility", f"{proj['feasibility_score']:.1f}")
                        scores_cols[2].metric("Innovation", f"{proj['innovation_score']:.1f}")
                        scores_cols[3].metric("Impact", f"{proj['impact_score']:.1f}")
                        scores_cols[4].metric("Scalability", f"{proj['scalability_score']:.1f}")
                        scores_cols[5].metric("Tech Depth", f"{proj['technical_depth_score']:.1f}")
                        
                        with st.expander("Judge's Feedback"):
                            st.write("**✅ Strengths:**")
                            st.write(proj["strengths"] if proj["strengths"] else "N/A")
                            st.write("**⚠️ Weaknesses:**")
                            st.write(proj["weaknesses"] if proj["weaknesses"] else "N/A")
                            st.write("**💡 Suggested Improvements:**")
                            st.write(proj["improvements"] if proj["improvements"] else "N/A")
                    
                    st.divider()

# ============================================================================
# PAGE 4: SUMMARY REPORT
# ============================================================================
elif page == "Summary Report":
    st.title("Summary Report - All Teams")
    
    projects = db.get_all_projects()
    
    if not projects or len(projects) == 0:
        st.warning("No projects submitted yet.")
    else:
        scored_projects = [p for p in projects if p["overall_score"] is not None]
        
        if not scored_projects:
            st.warning("No scored projects available.")
        else:
            st.subheader("Overall Statistics")
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Projects", len(projects))
            with col2:
                avg_score = np.mean([p["overall_score"] for p in scored_projects])
                st.metric("Average Score", f"{avg_score:.2f}/10")
            with col3:
                max_score = max([p["overall_score"] for p in scored_projects])
                st.metric("Highest Score", f"{max_score:.2f}/10")
            with col4:
                st.metric("Total Teams", len(db.get_all_teams()))
            
            st.subheader("Score Distribution")
            
            scores = [p["overall_score"] for p in scored_projects]
            hist_data = pd.DataFrame({"Overall Score": scores})
            st.bar_chart(hist_data["Overall Score"].value_counts().sort_index())
            
            st.subheader("Average Scores by Criterion")
            
            criteria_avg = {
                "Relevance": np.mean([p["relevance_score"] for p in scored_projects if p["relevance_score"]]),
                "Feasibility": np.mean([p["feasibility_score"] for p in scored_projects if p["feasibility_score"]]),
                "Innovation": np.mean([p["innovation_score"] for p in scored_projects if p["innovation_score"]]),
                "Impact": np.mean([p["impact_score"] for p in scored_projects if p["impact_score"]]),
                "Scalability": np.mean([p["scalability_score"] for p in scored_projects if p["scalability_score"]]),
                "Technical Depth": np.mean([p["technical_depth_score"] for p in scored_projects if p["technical_depth_score"]])
            }
            
            criteria_df = pd.DataFrame({
                "Criterion": list(criteria_avg.keys()),
                "Average Score": list(criteria_avg.values())
            })
            
            st.bar_chart(criteria_df.set_index("Criterion"))
            
            st.subheader("Top 5 Projects")
            
            top_5 = scored_projects[:5]
            for idx, proj in enumerate(top_5):
                with st.expander(f"#{idx+1} - {proj['project_name']} ({proj['team_name']}) - Score: {proj['overall_score']:.2f}"):
                    st.write("**Problem:**", proj["problem"][:200] + "..." if len(proj["problem"]) > 200 else proj["problem"])
                    st.write("**Strengths:**", proj["strengths"])
                    # Deletion option in summary as well
                    confirm_key = f"confirm_delete_summary_{proj['id']}"
                    if confirm_key not in st.session_state:
                        st.session_state[confirm_key] = False
                    if st.button("Delete Project", key=f"summary_delete_btn_{proj['id']}"):
                        st.session_state[confirm_key] = True
                    if st.session_state.get(confirm_key):
                        st.warning("Are you sure you want to delete this project? This action cannot be undone.")
                        if st.button("Confirm Delete", key=f"summary_confirm_delete_btn_{proj['id']}"):
                            db.delete_project(proj['id'])
                            st.session_state['deleted_project_id'] = proj['id']
                            st.success("Project deleted.")
                        if st.button("Cancel", key=f"summary_cancel_delete_btn_{proj['id']}"):
                            st.session_state[confirm_key] = False
            
            st.subheader("Submissions Over Time")
            
            submission_dates = [p["submission_date"] for p in projects]
            date_counts = pd.DataFrame({"Date": submission_dates}).groupby("Date").size()
            st.line_chart(date_counts)
            
            st.subheader("Export Data")
            
            export_data = []
            for p in scored_projects:
                export_data.append({
                    "Team Name": p["team_name"],
                    "Project Name": p["project_name"],
                    "Overall Score": round(p["overall_score"], 2),
                    "Relevance": round(p["relevance_score"], 2),
                    "Feasibility": round(p["feasibility_score"], 2),
                    "Innovation": round(p["innovation_score"], 2),
                    "Impact": round(p["impact_score"], 2),
                    "Scalability": round(p["scalability_score"], 2),
                    "Technical Depth": round(p["technical_depth_score"], 2),
                    "Submission Date": p["submission_date"]
                })
            
            export_df = pd.DataFrame(export_data)
            csv = export_df.to_csv(index=False)
            
            st.download_button(
                label="Download Full Report (CSV)",
                data=csv,
                file_name=f"hackathon_report_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
