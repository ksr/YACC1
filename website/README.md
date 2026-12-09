# website/ — the YACC1 project website

The project website is built from this repository's own documents with [MkDocs](https://www.mkdocs.org/) and the
[Material](https://squidfunk.github.io/mkdocs-material/) theme. The documents stay where they are; the site is
a readable view of them, with navigation and search.

| File | What |
|---|---|
| `home.md` | the visitor home page (the site's index) |
| `stage.py` | copies the documents the site uses into `stage/`, keeping their repository paths so the links between them work, and generates the extra pages |
| `hooks.py` | MkDocs hook: a link to a repository file that is not part of the site becomes a link to that file on GitHub (branch `main`); a card's theory or version page with no picture at its top gets one, the photo of that version in `media/` (`<card> v<version> top.jpeg`), else its render in `docs/cards/images/`, captioned as which; the build names any render older than its board |
| `mkdocs.yml` | the site: navigation, theme, Markdown extensions |
| `mkdocs-publish.yml` | `mkdocs.yml` + the Google Analytics tag (G-X7P96DTCNE); only the published build carries it |
| `requirements.txt` | the Python packages, pinned |
| `build.sh` | stage + build (installs the packages into `venv/` on the first run, which needs the network) |

    website/build.sh            build into website/site/
    website/build.sh serve      ... and serve it at http://127.0.0.1:8765 (Ctrl-C stops it)
    website/build.sh publish    the build to publish (with Google Analytics)

`venv/`, `stage/` and `site/` are rebuilt each time and not committed. Previews leave the analytics tag out, so
looking at the site locally is not counted as a visit.

**Publishing.** `.github/workflows/website.yml` runs on every push to `main` (or by hand: Actions -> website -> Run
workflow): it builds `website/build.sh publish` on GitHub's machine, so every push proves the site builds. It deploys
to GitHub Pages only when the repository variable `PAGES_DEPLOY` is `true` (Settings -> Secrets and variables ->
Actions -> Variables) and Pages is on (Settings -> Pages -> Source: GitHub Actions); both are set, and the site is live
at `https://yacc1.cottageworker.com` (a CNAME record at the domain's DNS host, Gandi, and the custom domain in
Settings -> Pages; `site_url` in `mkdocs-publish.yml` names it). The site's links to source files go to the public
copy, `github.com/ksr/YACC1` (`hooks.py`).

---
*Public copy: `.github/workflows/website.yml` named in this document is kept in the private repository and not in this copy (`KEPT-PRIVATE.md` at the copy's root says why and where to get other people's work).*
