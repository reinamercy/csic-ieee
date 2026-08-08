# Paper TODOs

Status: **all executable items resolved.** `main.tex` has zero remaining
inline `[TODO]` markers and compiles cleanly (`pdflatex → bibtex →
pdflatex → pdflatex`, 7 pages, zero errors, zero `LaTeX/Package Warning`
lines, zero `Overfull \hbox`). Only items that require a human decision or
external team input remain, listed under "Open — requires human input"
below.

## Compilation — RESOLVED
- [x] Compiled with the now-available BasicTeX install
      (`/Library/TeX/texbin` on PATH). Fixed one blocking issue along the
      way: `\usepackage{multirow}` was imported but never used, and
      installing `multirow.sty` required `sudo` (no interactive password
      available) — removed the unused import instead. Also tightened the
      Table VI (`tab:security`) column widths (`p{2.3cm}`/`c`/`p{3.5cm}`,
      `\small`, reduced `\tabcolsep`) to clear an ~38pt `Overfull \hbox`.
      Final build: `paper/main.pdf`, `paper/paper.pdf`, and root
      `paper.pdf` are all up to date (794,303 bytes, 7 pages).

## Author block — RESOLVED
- [x] All five team members (Reina Mercy R, Rahul Ramamoorthy, Sylesh
      Pavendan, Sanjay S, Madhanraj M) are in the `\author{}` block using
      standard `\IEEEauthorblockN`/`\IEEEauthorblockA` pairs separated by
      `\and`. (`\linebreakand` was tried first for an explicit 3+2 row
      split but isn't defined in this IEEEtran version — reverted to
      plain `\and` and let the class auto-balance the flow.) Verified: no
      overfull boxes on the title page, no undefined-control-sequence
      errors.

## Evaluation methodology (Section V) — RESOLVED (converted to prose)
- [x] Dataset provenance / hardware / cross-validation caveats are
      written up in **Section V-E, "Scope and Threats to Validity"**
      rather than left as TODOs. The underlying facts (actual dataset
      source, exact hardware) are still not known to this drafting
      pass — see "Open" below.

## Figures — RESOLVED
- [x] `architecture1.png` / `architecture2.png` embedded in Section III
      as `fig:arch1` / `fig:arch2` with full step-by-step narrative text.
- [x] `performance_stats.png` generated from `benchmarks/stats.txt` via
      `paper/generate_performance_chart.py`.
- [x] Deleted the now-unused placeholder `paper/figures/architecture.png`
      (the earlier matplotlib-rendered 6-node schematic, superseded by
      `architecture1.png`) for a clean `figures/` directory. The
      generator script (`paper/generate_architecture_diagram.py`) is
      still present if it's ever needed again.

## Citations — RESOLVED
- [x] `[siem_survey]` — verified exact match (Bhatt, Manadhata, Zomlot,
      IEEE Security & Privacy, vol. 12, no. 5, pp. 35–41, 2014).
- [x] `[blockchain_forensics]` — replaced fabricated placeholder with a
      verified real citation (Khan et al., "MF-Ledger," IEEE Access,
      vol. 9, pp. 103637–103650, 2021).
- [x] `[forensic_readiness]` — verified exact match (Rowlingson,
      International Journal of Digital Evidence, vol. 2, no. 3,
      pp. 1–28, 2004); no change needed.
- [x] `[lotl2021]` — verified there is no single MITRE page literally
      titled "Living off the Land Techniques"; retitled the citation to
      "MITRE ATT&CK: Enterprise Matrix" (the framework/website itself),
      which is how this resource is conventionally cited, rather than
      implying a specific document that doesn't exist under that name.
- [x] `[deeplog]`, `[loganomaly]`, `[isolation_forest]`, `[drain]`,
      `[shap]`, `[merkle]` — previously confirmed as well-known,
      high-confidence citations; unchanged.

## Open — requires human input (not executable by this pass)
- [ ] **Content review**: have a team member confirm the Isolation
      Forest / SHAP / Qdrant / BERT-redaction-transformer / two-pass LLM
      integration details in Section III-C against the actual running
      source (`app/detection/`, `app/features/`, the Operation Room
      report-generation module). These descriptions are grounded in the
      manually-provided `architecture2.png` diagram, which itself has
      not been cross-checked against the codebase.
- [ ] **Dataset/hardware specifics**: if real dataset provenance and
      evaluation-hardware details become available, replace the generic
      "maintained alongside the benchmark script" sentence in
      Section V-E with the specifics, and consider corroborating the
      1.0000 Precision/Recall/F1 result on a held-out split.
- [ ] **Optional**: convert the inline `\bibitem` list to a `.bib` file +
      `natbib`/`biblatex` if the target venue requires it — not needed
      for the current IEEE conference template, left as a future
      convenience if the paper moves to a different submission pipeline.

## Environment notes
- `paper/.venv` (matplotlib) is `.gitignore`d via `paper/.gitignore`;
  still used by `generate_performance_chart.py` for
  `performance_stats.png` regeneration if `benchmarks/stats.txt` changes.
