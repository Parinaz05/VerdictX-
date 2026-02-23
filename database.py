import sqlite3
import json


class HackathonDatabase:

    def __init__(self, db_path="hackathon_projects.db"):
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        self._create_tables()

    def _create_tables(self):

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_name TEXT,
            team_name TEXT,
            problem TEXT,
            solution TEXT,
            submission_date TEXT
        )
        """)

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS embeddings (
            project_id INTEGER,
            embedding TEXT
        )
        """)

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS scores (
            project_id INTEGER PRIMARY KEY,
            relevance_score REAL,
            feasibility_score REAL,
            innovation_score REAL,
            impact_score REAL,
            scalability_score REAL,
            technical_depth_score REAL,
            uniqueness_score REAL,
            overall_score REAL,
            strengths TEXT,
            weaknesses TEXT,
            improvements TEXT,
            similar_project TEXT,
            similarity_score REAL
        )
        """)

        self.conn.commit()

    def add_project(self, name, team, problem, solution, submission_date):

        self.cursor.execute("""
        INSERT INTO projects (project_name, team_name, problem, solution, submission_date)
        VALUES (?, ?, ?, ?, ?)
        """, (name, team, problem, solution, submission_date))

        self.conn.commit()
        return self.cursor.lastrowid

    def save_embedding(self, project_id, embedding):

        embedding_json = json.dumps(embedding.tolist())

        self.cursor.execute("""
        INSERT INTO embeddings (project_id, embedding)
        VALUES (?, ?)
        """, (project_id, embedding_json))

        self.conn.commit()

    def get_all_embeddings(self):

        self.cursor.execute("SELECT embedding FROM embeddings")
        rows = self.cursor.fetchall()

        return [json.loads(row["embedding"]) for row in rows]

    def save_scores(self, project_id, scores, similar_project, similarity_score):
        """Save evaluation scores for a project"""
        self.cursor.execute("""
        INSERT OR REPLACE INTO scores 
        (project_id, relevance_score, feasibility_score, innovation_score, 
         impact_score, scalability_score, technical_depth_score, 
         uniqueness_score, overall_score, strengths, weaknesses, improvements,
         similar_project, similarity_score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            project_id,
            scores.get("relevance_score", 0),
            scores.get("feasibility_score", 0),
            scores.get("innovation_score", 0),
            scores.get("impact_score", 0),
            scores.get("scalability_score", 0),
            scores.get("technical_depth_score", 0),
            scores.get("uniqueness_score", 0),
            scores.get("overall_score", 0),
            scores.get("strengths", ""),
            scores.get("weaknesses", ""),
            scores.get("improvements", ""),
            similar_project,
            similarity_score
        ))
        self.conn.commit()

    def get_all_projects(self):
        """Get all projects with their scores"""
        self.cursor.execute("""
        SELECT p.*, s.* 
        FROM projects p
        LEFT JOIN scores s ON p.id = s.project_id
        ORDER BY s.overall_score DESC
        """)
        return self.cursor.fetchall()

    def get_project_by_id(self, project_id):
        """Get a single project with its scores"""
        self.cursor.execute("""
        SELECT p.*, s.* 
        FROM projects p
        LEFT JOIN scores s ON p.id = s.project_id
        WHERE p.id = ?
        """, (project_id,))
        return self.cursor.fetchone()

    def delete_project(self, project_id):
        """Delete a project and its related embeddings and scores."""
        # Delete scores
        self.cursor.execute("DELETE FROM scores WHERE project_id = ?", (project_id,))
        # Delete embeddings
        self.cursor.execute("DELETE FROM embeddings WHERE project_id = ?", (project_id,))
        # Delete project
        self.cursor.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        self.conn.commit()

    def get_all_teams(self):
        """Get list of all unique teams"""
        self.cursor.execute("SELECT DISTINCT team_name FROM projects ORDER BY team_name")
        return [row["team_name"] for row in self.cursor.fetchall()]
