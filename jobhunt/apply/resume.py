from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[2]


def ensure_master_pdf(cfg: dict) -> Path:
    """Return a usable resume PDF path. Prefer compiled LaTeX, else fallback CV."""
    out = ROOT / cfg.get("paths", {}).get("resume_pdf", "resume/AryanSingla_Resume.pdf")
    out.parent.mkdir(parents=True, exist_ok=True)
    tex = ROOT / cfg.get("paths", {}).get("resume_tex", "resume/main.tex")
    fallback = ROOT / cfg.get("paths", {}).get("master_pdf_fallback", "AryanSingla_CV.pdf")

    if tex.exists() and _have_latex():
        compiled = _compile_tex(tex, out.parent)
        if compiled and compiled.exists():
            if compiled.resolve() != out.resolve():
                shutil.copy2(compiled, out)
            return out

    if out.exists():
        return out
    if fallback.exists():
        shutil.copy2(fallback, out)
        return out
    raise FileNotFoundError("No resume PDF available. Add resume/main.tex or AryanSingla_CV.pdf")


def tailored_pdf(cfg: dict, skill_hits: list[str], company: str, title: str) -> Path:
    """Light keyword boost: rewrite a skills line in LaTeX if possible, else reuse master PDF."""
    master = ensure_master_pdf(cfg)
    tex = ROOT / cfg.get("paths", {}).get("resume_tex", "resume/main.tex")
    out_dir = ROOT / cfg.get("paths", {}).get("output_dir", "output") / "resumes"
    out_dir.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", f"{company}_{title}")[:60]
    dest = out_dir / f"{safe}.pdf"

    if not tex.exists() or not _have_latex() or not skill_hits:
        shutil.copy2(master, dest)
        return dest

    raw = tex.read_text(encoding="utf-8")
    boost = ", ".join(skill_hits[:8])
    if "%JOBHUNT_SKILLS%" in raw:
        raw = raw.replace("%JOBHUNT_SKILLS%", boost)
    else:
        raw = raw.replace(
            "\\begin{document}",
            "\\begin{document}\n% auto skills boost: " + boost + "\n",
            1,
        )
    build = out_dir / "build"
    build.mkdir(parents=True, exist_ok=True)
    tmp = build / "tailored.tex"
    tmp.write_text(raw, encoding="utf-8")
    compiled = _compile_tex(tmp, build)
    if compiled and compiled.exists():
        shutil.copy2(compiled, dest)
        return dest
    shutil.copy2(master, dest)
    return dest


def cover_note(applicant: dict, job_title: str, company: str, skill_hits: list[str], max_chars: int = 1200) -> str:
    name = applicant.get("full_name") or "Aryan Singla"
    skills = ", ".join(skill_hits[:6]) or "backend systems, APIs, cloud"
    note = (
        f"Hi,\n\nI'm {name}, a Software Engineer with 3+ years building production backend "
        f"systems (Python/JS/TS, AWS, Redis, microservices). I'm applying for {job_title} at {company}. "
        f"Recently I cut API latency ~67% with SQS/event-driven design and shipped AI recruitment workflows. "
        f"Strong fit on: {skills}.\n\nHappy to share more — thanks for reviewing.\n\n{name}\n"
        f"{applicant.get('email','')}\n{applicant.get('phone','')}\n{applicant.get('linkedin','')}"
    )
    return note[:max_chars]


def _have_latex() -> bool:
    return bool(shutil.which("pdflatex") or shutil.which("xelatex") or shutil.which("tectonic"))


def _compile_tex(tex: Path, out_dir: Path) -> Optional[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    engine = shutil.which("pdflatex") or shutil.which("xelatex")
    if shutil.which("tectonic"):
        proc = subprocess.run(
            ["tectonic", "-o", str(out_dir), str(tex)],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            pdf = out_dir / (tex.stem + ".pdf")
            return pdf if pdf.exists() else None
        return None
    if not engine:
        return None
    proc = subprocess.run(
        [engine, "-interaction=nonstopmode", "-output-directory", str(out_dir), str(tex)],
        capture_output=True,
        text=True,
    )
    pdf = out_dir / (tex.stem + ".pdf")
    return pdf if proc.returncode == 0 and pdf.exists() else None
