"""
Report generation module for hackathon project evaluations.
"""
from typing import List, Tuple, Dict, Optional
from datetime import datetime
import os


class ReportGenerator:
    """Generates summary and detailed reports for hackathon projects."""
    
    @staticmethod
    def generate_summary_report(projects_with_scores: List[Tuple[Dict, Optional[Dict]]]) -> str:
        """
        Generate a summary report with rankings and overall statistics.
        
        Args:
            projects_with_scores: List of (project, score) tuples
        
        Returns:
            Formatted summary report as string
        """
        if not projects_with_scores:
            return "No projects found in database."
        
        # Separate scored and unscored projects
        scored_projects = [(p, s) for p, s in projects_with_scores if s is not None]
        unscored_projects = [p for p, s in projects_with_scores if s is None]
        
        # Sort scored projects by overall score (descending)
        scored_projects.sort(key=lambda x: x[1]['overall_score'], reverse=True)
        
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("HACKATHON PROJECT EVALUATION - SUMMARY REPORT".center(80))
        report_lines.append("=" * 80)
        report_lines.append("")
        report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append(f"Total Projects: {len(projects_with_scores)}")
        report_lines.append(f"Scored Projects: {len(scored_projects)}")
        report_lines.append(f"Awaiting Scoring: {len(unscored_projects)}")
        report_lines.append("")
        
        if scored_projects:
            # Statistics
            all_scores = [s['overall_score'] for _, s in scored_projects]
            avg_score = sum(all_scores) / len(all_scores)
            max_score = max(all_scores)
            min_score = min(all_scores)
            
            report_lines.append("-" * 80)
            report_lines.append("STATISTICS")
            report_lines.append("-" * 80)
            report_lines.append(f"Average Overall Score: {avg_score:.2f}/10")
            report_lines.append(f"Highest Score: {max_score:.2f}/10")
            report_lines.append(f"Lowest Score: {min_score:.2f}/10")
            report_lines.append("")
            
            # Rankings
            report_lines.append("-" * 80)
            report_lines.append("PROJECT RANKINGS")
            report_lines.append("-" * 80)
            report_lines.append(f"{'Rank':<6} {'Project Name':<30} {'Team':<20} {'Score':<10}")
            report_lines.append("-" * 80)
            
            for rank, (project, score) in enumerate(scored_projects, 1):
                project_name = project['project_name'][:28]
                team_name = project['team_name'][:18]
                overall_score = score['overall_score']
                
                # Add medal emoji for top 3
                medal = ""
                if rank == 1:
                    medal = "🥇 "
                elif rank == 2:
                    medal = "🥈 "
                elif rank == 3:
                    medal = "🥉 "
                
                report_lines.append(
                    f"{medal}{rank:<4} {project_name:<30} {team_name:<20} {overall_score:.2f}/10"
                )
            
            report_lines.append("")
            
            # Top 3 detailed breakdown
            report_lines.append("-" * 80)
            report_lines.append("TOP 3 PROJECTS - DETAILED SCORES")
            report_lines.append("-" * 80)
            
            for rank, (project, score) in enumerate(scored_projects[:3], 1):
                report_lines.append("")
                report_lines.append(f"#{rank} - {project['project_name']} (Team: {project['team_name']})")
                report_lines.append(f"    Overall Score:    {score['overall_score']:.2f}/10")
                report_lines.append(f"    Uniqueness:       {score['uniqueness_score']:.2f}/10")
                report_lines.append(f"    Optimality:       {score['optimality_score']:.2f}/10")
        
        # Unscored projects
        if unscored_projects:
            report_lines.append("")
            report_lines.append("-" * 80)
            report_lines.append("PROJECTS AWAITING EVALUATION")
            report_lines.append("-" * 80)
            for project in unscored_projects:
                report_lines.append(f"  • {project['project_name']} (Team: {project['team_name']})")
        
        report_lines.append("")
        report_lines.append("=" * 80)
        
        return "\n".join(report_lines)
    
    @staticmethod
    def generate_detailed_report(project: Dict, score: Optional[Dict]) -> str:
        """
        Generate a detailed report for a single project.
        
        Args:
            project: Project data dictionary
            score: Score data dictionary (optional)
        
        Returns:
            Formatted detailed report as string
        """
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("DETAILED PROJECT EVALUATION REPORT".center(80))
        report_lines.append("=" * 80)
        report_lines.append("")
        
        # Project Information
        report_lines.append("PROJECT INFORMATION")
        report_lines.append("-" * 80)
        report_lines.append(f"Project Name:     {project['project_name']}")
        report_lines.append(f"Team Name:        {project['team_name']}")
        report_lines.append(f"Submission Date:  {project['submission_date']}")
        report_lines.append(f"Entry Date:       {project['created_at'][:10]}")
        report_lines.append("")
        
        # Problem Statement
        report_lines.append("PROBLEM STATEMENT")
        report_lines.append("-" * 80)
        report_lines.append(ReportGenerator._wrap_text(project['problem_statement']))
        report_lines.append("")
        
        # Solution
        report_lines.append("SOLUTION")
        report_lines.append("-" * 80)
        report_lines.append(ReportGenerator._wrap_text(project['solution']))
        report_lines.append("")
        
        # Evaluation Scores
        if score:
            report_lines.append("EVALUATION SCORES")
            report_lines.append("-" * 80)
            report_lines.append(f"Overall Score:      {score['overall_score']:.2f}/10")
            report_lines.append(f"Uniqueness Score:   {score['uniqueness_score']:.2f}/10")
            report_lines.append(f"Optimality Score:   {score['optimality_score']:.2f}/10")
            report_lines.append(f"Evaluated At:       {score['scored_at']}")
            report_lines.append("")
            
            # Score Visualization
            report_lines.append("SCORE VISUALIZATION")
            report_lines.append("-" * 80)
            report_lines.append(f"Uniqueness:  {ReportGenerator._create_bar(score['uniqueness_score'])} {score['uniqueness_score']:.1f}")
            report_lines.append(f"Optimality:  {ReportGenerator._create_bar(score['optimality_score'])} {score['optimality_score']:.1f}")
            report_lines.append(f"Overall:     {ReportGenerator._create_bar(score['overall_score'])} {score['overall_score']:.1f}")
            report_lines.append("")
            
            # Feedback
            report_lines.append("DETAILED FEEDBACK")
            report_lines.append("-" * 80)
            report_lines.append("")
            report_lines.append("Uniqueness:")
            report_lines.append(ReportGenerator._wrap_text(score.get('uniqueness_feedback', 'No feedback available'), indent=2))
            report_lines.append("")
            report_lines.append("Optimality:")
            report_lines.append(ReportGenerator._wrap_text(score.get('optimality_feedback', 'No feedback available'), indent=2))
        else:
            report_lines.append("EVALUATION STATUS")
            report_lines.append("-" * 80)
            report_lines.append("This project has not been evaluated yet.")
        
        report_lines.append("")
        report_lines.append("=" * 80)
        
        return "\n".join(report_lines)
    
    @staticmethod
    def generate_all_detailed_reports(projects_with_scores: List[Tuple[Dict, Optional[Dict]]]) -> str:
        """
        Generate detailed reports for all projects.
        
        Args:
            projects_with_scores: List of (project, score) tuples
        
        Returns:
            Combined detailed reports as string
        """
        if not projects_with_scores:
            return "No projects found in database."
        
        reports = []
        for project, score in projects_with_scores:
            reports.append(ReportGenerator.generate_detailed_report(project, score))
            reports.append("\n" * 2)
        
        return "\n".join(reports)
    
    @staticmethod
    def save_report_to_file(report: str, filename: str = None) -> str:
        """
        Save a report to a file.
        
        Args:
            report: Report content as string
            filename: Output filename (auto-generated if not provided)
        
        Returns:
            Path to the saved file
        """
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"hackathon_report_{timestamp}.txt"
        
        # Create reports directory if it doesn't exist
        reports_dir = "reports"
        os.makedirs(reports_dir, exist_ok=True)
        
        filepath = os.path.join(reports_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report)
        
        return filepath
    
    @staticmethod
    def _wrap_text(text: str, width: int = 78, indent: int = 0) -> str:
        """Wrap text to specified width with optional indentation."""
        import textwrap
        indent_str = " " * indent
        wrapper = textwrap.TextWrapper(
            width=width - indent,
            initial_indent=indent_str,
            subsequent_indent=indent_str,
            break_long_words=False,
            break_on_hyphens=False
        )
        return wrapper.fill(text)
    
    @staticmethod
    def _create_bar(score: float, max_width: int = 30) -> str:
        """Create a visual bar representation of a score."""
        filled = int((score / 10) * max_width)
        empty = max_width - filled
        return f"[{'█' * filled}{'░' * empty}]"
