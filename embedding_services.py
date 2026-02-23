from sentence_transformers import SentenceTransformer
import numpy as np
import streamlit as st
from evaluation_dataset import EVALUATION_DATASET


@st.cache_resource
def load_model():
    return SentenceTransformer("all-MiniLM-L6-v2")


@st.cache_resource
def precompute_dataset_embeddings():
    model = load_model()

    problem_texts = [
        item["problem_statement"]
        for item in EVALUATION_DATASET
    ]

    solution_texts = [
        item["solution"]
        for item in EVALUATION_DATASET
    ]

    problem_embeddings = model.encode(problem_texts, normalize_embeddings=True)
    solution_embeddings = model.encode(solution_texts, normalize_embeddings=True)

    return problem_embeddings, solution_embeddings


class EmbeddingService:

    def __init__(self):
        self.model = load_model()
        self.dataset_problem_embeddings, self.dataset_solution_embeddings = precompute_dataset_embeddings()

    def generate_embedding(self, text: str):
        return self.model.encode(text, normalize_embeddings=True)

    def calculate_similarity_penalty(self, problem_text: str, solution_text: str):

        problem_embedding = self.generate_embedding(problem_text)
        solution_embedding = self.generate_embedding(solution_text)

        # Cosine similarity (dot product since normalized)
        problem_similarities = np.dot(self.dataset_problem_embeddings, problem_embedding)
        solution_similarities = np.dot(self.dataset_solution_embeddings, solution_embedding)

        combined_similarities = (problem_similarities * 0.6) + (solution_similarities * 0.4)

        max_index = int(np.argmax(combined_similarities))
        max_similarity = float(np.max(combined_similarities))

        most_similar_project = EVALUATION_DATASET[max_index]["project_name"]

        # Smooth penalty curve
        penalty = max(0.0, max_similarity - 0.75)

        # Build per-project similarity list
        all_sim = []
        for idx, item in enumerate(EVALUATION_DATASET):
            all_sim.append({
                "project_name": item.get("project_name"),
                "problem_similarity": round(float(problem_similarities[idx]), 3),
                "solution_similarity": round(float(solution_similarities[idx]), 3),
                "combined_similarity": round(float(combined_similarities[idx]), 3)
            })

        # Sort descending by combined similarity for convenience
        all_sim_sorted = sorted(all_sim, key=lambda x: x["combined_similarity"], reverse=True)

        similarity_details = {
            "problem_similarity": round(float(problem_similarities[max_index]), 3),
            "solution_similarity": round(float(solution_similarities[max_index]), 3),
            "combined_similarity": round(max_similarity, 3),
            "most_similar_project": most_similar_project,
            "all_similarities": all_sim_sorted
        }

        return penalty, similarity_details
