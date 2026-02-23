import json
from scorer import ProjectScorer

if __name__ == '__main__':
    scorer = ProjectScorer()
    problem = "Reduce urban waste by improving recycling collection and incentives."
    solution = "Implement neighborhood smart bins that track weight and reward users with credits. Includes mobile app and sensor network."
    res = scorer.score_project_multi_judge(problem, solution, similarity_penalty=0.1)
    print(json.dumps(res, indent=2))
