from pathlib import Path


FRONTEND_ROOT = Path(__file__).resolve().parents[2] / "frontend"


def test_frontend_uses_safe_user_content_rendering():
    javascript = (FRONTEND_ROOT / "app.js").read_text(encoding="utf-8")
    assert ".innerHTML" not in javascript
    assert "insertAdjacentHTML" not in javascript
    assert ".textContent" in javascript


def test_unified_application_exposes_primary_modes_and_accessibility_contracts():
    html = (FRONTEND_ROOT / "index.html").read_text(encoding="utf-8")
    assert 'data-mode="drive"' in html
    assert 'data-mode="report"' in html
    assert 'data-mode="community"' in html
    assert 'aria-live="polite"' in html
    assert "viewport-fit=cover" in html
