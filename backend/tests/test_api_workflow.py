import os
import sys
from pathlib import Path

# Ensure backend package is importable and use an isolated test SQLite database
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB_PATH = BACKEND_DIR / "test_skillbridge.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["LLM_PROVIDER"] = "fallback"
os.environ["EMBEDDING_PROVIDER"] = "lightweight"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


def test_full_career_gap_and_roadmap_workflow():
    with TestClient(app) as client:
        # 1. Health check
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "healthy"

        # 2. Register a new student
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Priya Sharma",
                "email": "priya@university.edu",
                "password": "StrongPassword123",
                "education_level": "B.Tech Computer Science",
                "college_university": "National Tech University",
                "graduation_year": 2027,
                "current_academic_year": "3rd Year",
                "preferred_career_domain": "Backend Engineering",
            },
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 3. Explore Target Job Roles (Module 2)
        roles_resp = client.get("/api/v1/roles?q=Backend")
        assert roles_resp.status_code == 200
        roles = roles_resp.json()
        assert any(r["title"] == "Backend Developer" for r in roles)
        backend_role = next(r for r in roles if r["title"] == "Backend Developer")

        role_detail = client.get(f"/api/v1/roles/{backend_role['id']}")
        assert role_detail.status_code == 200
        assert len(role_detail.json()["requirements"]) >= 8
        assert len(role_detail.json()["ai_suggested_skills"]) >= 3

        # 4. Update profile with target role and a project mentioning Docker (unverified!)
        prof_upd = client.put(
            "/api/v1/profile",
            headers=headers,
            json={
                "target_role_ids": [backend_role["id"]],
                "previous_projects": [
                    {
                        "title": "Starter Blog",
                        "tech_stack": ["Python", "Docker"],
                        "description": "Ran a container locally using Docker.",
                    }
                ],
            },
        )
        assert prof_upd.status_code == 200
        assert prof_upd.json()["target_role_ids"] == [backend_role["id"]]

        # 5. Add skills using semantic aliases ("Postgres" -> "PostgreSQL", "Py" -> "Python")
        s1 = client.post(
            "/api/v1/profile/skills",
            headers=headers,
            json={"skill_name": "Python", "self_proficiency": 2},
        )
        assert s1.status_code == 201
        assert s1.json()["canonical_name"] == "Python"
        assert s1.json()["verification_status"] == "self_reported"

        s2 = client.post(
            "/api/v1/profile/skills",
            headers=headers,
            json={"skill_name": "Postgres", "self_proficiency": 2},
        )
        assert s2.status_code == 201
        assert s2.json()["canonical_name"] == "PostgreSQL"

        # 6. Industry JD Analyzer (Module 3)
        jd_resp = client.post(
            "/api/v1/industry/analyze-jd",
            json={
                "target_role_id": backend_role["id"],
                "job_description": (
                    "Looking for a Backend Engineer skilled in Python, FastAPI, PostgreSQL, "
                    "REST APIs, Docker, and bonus familiarity with GraphQL and Redis."
                ),
            },
        )
        assert jd_resp.status_code == 200
        jd_data = jd_resp.json()
        extracted_names = {e["skill_name"] for e in jd_data["extracted_skills"]}
        assert "Python" in extracted_names
        assert "PostgreSQL" in extracted_names

        # 7. Skill Gap Analysis (Module 4) — Docker is in project text, MUST still be Missing!
        gap_resp = client.get(f"/api/v1/gap-analysis/{backend_role['id']}", headers=headers)
        assert gap_resp.status_code == 200
        gap = gap_resp.json()
        assert "Docker" in gap["resume_note"]
        docker_item = next(i for i in gap["items"] if i["skill_name"] == "Docker")
        assert docker_item["status"] == "Missing"
        assert gap["verified_readiness_score"] == 0.0
        assert gap["overall_readiness_score"] > 0.0

        # 8. Verify Python via Practical Skill Assessment
        python_skill_id = s1.json()["skill_id"]
        assess_get = client.get(f"/api/v1/assessments/{python_skill_id}")
        assert assess_get.status_code == 200
        # Correct answers for seeded Python quiz are indices [1, 1, 1, 2]
        assess_sub = client.post(
            f"/api/v1/assessments/{python_skill_id}/submit",
            headers=headers,
            json={"answers": [1, 1, 1, 2]},
        )
        assert assess_sub.status_code == 200
        assert assess_sub.json()["passed"] is True
        assert assess_sub.json()["score"] == 100.0

        # Re-run gap analysis — verified readiness score should now be > 0!
        gap_after_quiz = client.get(f"/api/v1/gap-analysis/{backend_role['id']}", headers=headers).json()
        assert gap_after_quiz["verified_readiness_score"] > 0.0
        assert gap_after_quiz["verified_count"] >= 1

        # 9. Generate Personalized Roadmap (Module 5) & check free resources (Module 6)
        rm_resp = client.post(f"/api/v1/roadmaps/generate/{backend_role['id']}", headers=headers)
        assert rm_resp.status_code == 201
        roadmap = rm_resp.json()
        # PostgreSQL was already Intermediate (Matched), so it should be skipped from gap items!
        roadmap_skill_names = [i["skill_name"] for i in roadmap["items"]]
        assert "PostgreSQL" not in roadmap_skill_names
        assert "FastAPI" in roadmap_skill_names

        # Check free resources attached to FastAPI item
        fastapi_item = next(i for i in roadmap["items"] if i["skill_name"] == "FastAPI")
        assert len(fastapi_item["resources"]) >= 1
        assert len(fastapi_item["mini_projects"]) >= 1

        # 10. Mark FastAPI item completed and verify readiness score rises dynamically
        initial_readiness = roadmap["readiness_score"]
        patch_resp = client.patch(
            f"/api/v1/roadmaps/items/{fastapi_item['id']}",
            headers=headers,
            json={"status": "completed"},
        )
        assert patch_resp.status_code == 200
        updated_rm = patch_resp.json()
        assert updated_rm["completed_items"] == 1
        assert updated_rm["readiness_score"] > initial_readiness

        # 11. Free Learning Resources Catalog (Module 6)
        res_resp = client.get("/api/v1/resources?q=FastAPI")
        assert res_resp.status_code == 200
        assert all(r["is_free"] is True for r in res_resp.json())
        assert any("FastAPI" in r["title"] for r in res_resp.json())
