import time

from app import main


def test_cleanup_prunes_both_job_stores(monkeypatch, tmp_path):
    """Regression: cleanup raised NameError on every request, and deadlocked over MAX_JOBS."""
    now = time.time()
    monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(main, "MAX_JOBS", 2)
    monkeypatch.setattr(main, "MAX_VARIATION_JOBS", 2)
    monkeypatch.setattr(main, "JOBS", {str(i): {"status": "done", "created_at": now + i} for i in range(4)})
    monkeypatch.setattr(main, "VARIATION_JOBS", {str(i): {"created_at": now + i} for i in range(4)})

    main._cleanup_expired_jobs()

    assert len(main.JOBS) <= 2
    assert sorted(main.VARIATION_JOBS) == ["2", "3"]
