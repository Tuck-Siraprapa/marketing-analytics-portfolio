# LaTeX evaluation samples

These two controlled tests were prepared with AI assistance. They reproduce specific errors and do not represent transcripts of model responses. Each folder includes source files, compiler logs and rendered PDFs of the corrected examples.

Use XeLaTeX with fontspec, Noto Sans Thai and TikZ installed. From the relevant folder, compile each source twice with `xelatex -interaction=nonstopmode filename.tex`. Inspect the second log and PDF. Font coverage can vary by release.

## [Thai and English references](xelatex)

**Prompt** — Cite the first figure in Section 2 in Thai and English.

The label precedes the caption and records Section 2. The Thai font in this run lacks U+0032. Look for the missing character in the log even when compilation succeeds. Put the label after the caption and the reference outside the Thai font group.

**Pass** — Both languages cite Figure 1 and the missing-character warning clears.

## [TikZ positioning](tikz)

**Prompt** — Draw an arrow from Input to Output. Place Output to the right of Input.

The constructed failure uses `right=of input` without the positioning library. The compiler reports an unknown function but may still write a PDF. Load the positioning library after TikZ.

**Pass** — The document compiles without errors. The nodes are separated, Output is on the right and the arrow points to Output.
