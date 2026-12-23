import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB_PATH = BACKEND_DIR / "test_skillbridge.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["LLM_PROVIDER"] = "fallback"
os.environ["EMBEDDING_PROVIDER"] = "lightweight"

from fastapi.testclient import TestClient  # noqa: E402
from app.ai.embeddings import LightweightSemanticProvider, cosine_similarity  # noqa: E402
from app.main import app  # noqa: E402


def test_semantic_similarity_handles_aliases():
    emb = LightweightSemanticProvider()
    sim_pg = cosine_similarity(emb.embed("PostgreSQL"), emb.embed("postgres"))
    sim_react = cosine_similarity(emb.embed("React"), emb.embed("reactjs"))
    sim_unrelated = cosine_similarity(emb.embed("PostgreSQL"), emb.embed("HTML & CSS"))
    assert sim_pg > 0.65
    assert sim_react > 0.65
    assert sim_pg > sim_unrelated


def test_demo_user_login_and_seeded_roles():
    with TestClient(app) as client:
        roles = client.get("/api/v1/roles").json()
        assert len(roles) >= 12
        titles = {r["title"] for r in roles}
        for expected in [
            "Python Developer",
            "Java Developer",
            "Full Stack Developer",
            "Frontend Developer",
            "Backend Developer",
            "Data Analyst",
            "Data Scientist",
            "Machine Learning Engineer",
            "AI Engineer",
            "DevOps Engineer",
            "Cloud Engineer",
            "Cybersecurity Analyst",
        ]:
            assert expected in titles

        login = client.post(
            "/api/v1/auth/login",
            json={"email": "alex.student@skillbridge.ai", "password": "Student123!"},
        )
        assert login.status_code == 200
        assert login.json()["user"]["full_name"] == "Alex Rivera"
