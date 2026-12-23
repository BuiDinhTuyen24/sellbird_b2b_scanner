from pathlib import Path
from mcna_radar.db import Database
from mcna_radar.scanner import classify

def test_classify_training_partner_signal():
    topic, score, qualified = classify('Công ty đang tìm kiếm đối tác đào tạo ChatGPT cho nhân viên', ('ChatGPT','Power BI'))
    assert qualified and topic == 'ChatGPT' and score >= 60

def test_classify_job_posting_is_not_training_lead():
    _, _, qualified = classify('Công ty tuyển dụng nhân viên biết Power BI', ('Power BI',))
    assert not qualified

def test_db_deduplicates_url_and_approval_is_one_time(tmp_path):
    db=Database(tmp_path/'leads.sqlite3')
    lead={'url':'https://example.vn/news/1','company':'Example','domain':'example.vn','title':'Training','snippet':'s','quote':'q','topic':'ChatGPT','score':80,'email':'hr@example.vn'}
    first=db.add_lead(lead); second=db.add_lead(lead)
    assert first and second is None
    assert db.claim_approval(first) is True
    assert db.claim_approval(first) is False
