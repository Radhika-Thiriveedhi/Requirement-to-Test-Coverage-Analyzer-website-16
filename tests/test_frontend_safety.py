"""Static security checks across TestMap JS assets and Jinja templates."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_static_js_contains_zero_unsafe_html_sinks():
    js_files = sorted((ROOT / "static" / "js").glob("*.js"))
    assert len(js_files) >= 5
    for js in js_files:
        src = js.read_text(encoding="utf-8")
        for forbidden in (".innerHTML", ".outerHTML", "insertAdjacentHTML", "document.write("):
            assert forbidden not in src, f"Unsafe DOM sink {forbidden} in {js.name}"
