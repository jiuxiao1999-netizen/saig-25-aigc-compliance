import pytest,review
@pytest.fixture(autouse=True)
def isolate(tmp_path,monkeypatch):
 monkeypatch.setattr(review,'DB',str(tmp_path/'limits.db'))
 for k in ('VLM_API_KEY','DASHSCOPE_API_KEY','VLM_AUTO_ON_UNMARKED','VLM_BASE_URL','VLM_MODEL','VLM_TIMEOUT_SEC','VLM_DAILY_LIMIT'):monkeypatch.delenv(k,raising=False)
