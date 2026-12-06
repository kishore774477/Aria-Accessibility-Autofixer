from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .checks import run_all_checks
from .evaluate import sweep
from .fixer import generate_fixes
from .parser import parse
from .sample_pages import SAMPLE_PAGES
from .scorer import score

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"


class ScanIn(BaseModel):
    html: str


def _issue_to_dict(i) -> dict:
    return {"check": i.check, "wcag": i.wcag, "severity": i.severity, "elem_id": i.elem_id,
            "message": i.message, "fixable": i.fixable}


def create_app(precompute: bool = True) -> FastAPI:
    app = FastAPI(title="Aria")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

    state = {}
    if precompute:
        state["sweep"] = sweep()

    @app.get("/api/meta")
    def meta():
        return {"name": "Aria", "samples": list(SAMPLE_PAGES.keys())}

    @app.get("/api/sample/{name}")
    def get_sample(name: str):
        if name not in SAMPLE_PAGES:
            raise HTTPException(404, "unknown sample")
        return {"name": name, "html": SAMPLE_PAGES[name]}

    @app.post("/api/scan")
    def scan(body: ScanIn):
        doc = parse(body.html)
        issues = run_all_checks(doc)
        return {"issues": [_issue_to_dict(i) for i in issues], "score": score(issues)}

    @app.post("/api/fix")
    def fix(body: ScanIn):
        doc = parse(body.html)
        issues = run_all_checks(doc)
        before_score = score(issues)
        fixed_html, records = generate_fixes(doc, issues)

        doc2 = parse(fixed_html)
        issues_after = run_all_checks(doc2)
        after_score = score(issues_after)

        return {
            "before": {"issues": [_issue_to_dict(i) for i in issues], "score": before_score},
            "after": {"issues": [_issue_to_dict(i) for i in issues_after], "score": after_score},
            "fixed_html": fixed_html,
            "fix_records": [{"check": r.issue.check, "description": r.description, "needs_human_review": r.needs_human_review} for r in records],
        }

    @app.get("/api/sweep")
    def get_sweep():
        if "sweep" not in state:
            state["sweep"] = sweep()
        return state["sweep"]

    if WEB_DIR.exists():
        app.mount("/web", StaticFiles(directory=str(WEB_DIR)), name="web")

        @app.get("/")
        def index():
            return RedirectResponse(url="/web/index.html")

    return app


app = create_app()
