# Project Structure
## Folders
- /src: sources for .tex and compiled .pdf files
- /src/courses: specific courses
- /src/courses/\[hw: homeworks\] \[lec: lectures\] \[megasum: course summeries\] \[scs: cheat shits\]
- /claude: claude's outputs
- /tex: packages and libraries, mentioned in /src using relative paths

## Instructions
- Unless explicitly mentioned otherwise, DO NOT change files in /src or /tex. Create your own files in /claude, with a new folder for each file. Save both the original .tex and the compiled .pdf. 
- Write your files for compilation in LuaLaTeX. All packages in ctan could be used. 
- Do not commit nor add files to git unless mentioned otherwise. 




# Building
- No build system (no Makefile/latexmk). Compile from inside the .tex file's own directory: `cd <dir> && lualatex -interaction=nonstopmode file.tex` (run twice for TOC/refs). Aux files (.aux, .log, .toc, .out, ...) are gitignored.
- Each document sits in its own folder next to its compiled PDF; folders are often numbered like `(1)`, `(2)` (quote paths in the shell because of parentheses/spaces).

# Architecture
- Documents are standalone and share code only via `/tex`, referenced with deep relative paths, e.g. `\documentclass{../../../../../tex/classes/homework}` and `\usepackage{../../../../../tex/packages/mathShortcuts}`. Count `../` carefully for the folder depth when creating a file in `/claude/<name>/` (e.g. `../../tex/...`).
- `/tex/classes`: `homework`/`homeworkEn` (hw), `megasumPreamble`/`noChapterMegasumPreamble` (course summaries), `styledArticle`.
- `/tex/packages`: `hebrewSupport` (RTL/Hebrew), `mathShortcuts` (math macros such as `\R`, `\ps`, `\vn`, `\inft`, `\cl`), `theoremsSupport`, `(he|en)fancysections`, `dataStructuresShortcuts`, `pythonListing`.
- Most course material is written in Hebrew (RTL); English files use the `En` variants. Older files may use XeLaTeX and old preambles.
- Check `/tex/packages/mathShortcuts.sty` for existing macros before defining new ones.
