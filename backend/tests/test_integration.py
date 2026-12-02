"""Run against the complete Compose stack in explicit mock mode."""
import os
import time
from uuid import uuid4

import httpx
import pymupdf
import pytest

BASE = os.getenv("RESEARCHIQ_TEST_URL")
pytestmark = pytest.mark.skipif(not BASE, reason="Requires the ResearchIQ Compose stack")


def register(client):
    response = client.post("/api/auth/register", json={
        "email": f"{uuid4()}@example.org", "password": "integration-passphrase",
    })
    assert response.status_code == 201, response.text
    assert "HttpOnly" in response.headers["set-cookie"]


def test_private_pdf_ingestion_retrieval_and_citations():
    with httpx.Client(base_url=BASE, timeout=15) as owner, httpx.Client(base_url=BASE, timeout=15) as stranger:
        assert owner.get("/api/ready").status_code == 200
        assert owner.get("/api/documents").status_code == 401
        validation = owner.post("/api/auth/register", json={
            "email": "researcher@example.org", "password": "private",
        })
        assert validation.status_code == 422 and '"private"' not in validation.text
        register(owner)
        register(stranger)
        assert owner.post("/api/documents", files={
            "file": ("bad.pdf", b"Not a PDF", "application/pdf"),
        }).status_code == 415
        assert owner.post("/api/search", json={"query": "methane"}, headers={
            "Origin": "https://invalid.example",
        }).status_code == 403
        with pymupdf.open() as pdf:
            pdf.set_metadata({"title": "Polar Ice Core Methane", "author": "Avery Chen"})
            pdf.new_page().insert_text((72, 72), "Published 2024\nAbstract\nIce cores preserve trapped air.\nIntroduction")
            pdf.new_page().insert_text((72, 72), "Ice core methane measurements revealed stable concentrations.")
            response = owner.post("/api/documents", files={
                "file": ("ice-core.pdf", pdf.tobytes(), "application/pdf"),
            })
        assert response.status_code == 202, response.text
        document_id = response.json()["id"]
        path = f"/api/documents/{document_id}"
        try:
            assert stranger.get(path).status_code == 404
            assert stranger.get(f"{path}/file").status_code == 404
            assert stranger.delete(path).status_code == 404
            assert stranger.get("/api/documents").json()["items"] == []
            for _ in range(35):
                document = owner.get(path).json()
                if document["status"] in {"ready", "failed"}:
                    break
                time.sleep(1)
            assert document["status"] == "ready", document
            assert document["title"] == "Polar Ice Core Methane"
            assert document["year"] == 2024 and document["page_count"] == 2
            query = {"query": "ice core methane measurements"}
            results = owner.post("/api/search", json=query).json()["results"]
            assert results[0]["page"] == 2 and results[0]["document_id"] == document_id
            assert stranger.post("/api/search", json=query).json()["results"] == []
            question = {"query": "What did ice core methane measurements reveal?"}
            answer = owner.post("/api/assistant", json=question).json()
            assert answer["status"] == "supported"
            assert any(source["page"] == 2 and source["chunk_id"] == results[0]["chunk_id"]
                       for source in answer["sources"])
            insufficient = owner.post("/api/assistant", json={"query": "What causes submarine cavitation?"})
            assert insufficient.json()["status"] == "insufficient"
            assert owner.get("/api/history").json()["items"][0]["query"] == query["query"]
            ieee = owner.get(f"{path}/citations").json()["citations"]["IEEE"]
            assert "Avery Chen" in ieee and "2024" in ieee
            assert owner.get(f"{path}/file").content.startswith(b"%PDF-")
        finally:
            assert owner.delete(path).status_code == 204
        assert owner.post("/api/auth/logout").status_code == 204
        assert owner.get("/api/auth/me").status_code == 401


def test_malformed_pdf_reaches_failed_state():
    with httpx.Client(base_url=BASE, timeout=15) as client:
        register(client)
        response = client.post("/api/documents", files={
            "file": ("malformed.pdf", b"%PDF-1.7\nmalformed", "application/pdf"),
        })
        assert response.status_code == 202, response.text
        path = f"/api/documents/{response.json()['id']}"
        try:
            for _ in range(30):
                document = client.get(path).json()
                if document["status"] == "failed":
                    break
                time.sleep(1)
            assert document["status"] == "failed", document
            assert document["error"]
        finally:
            assert client.delete(path).status_code == 204
