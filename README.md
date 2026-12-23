# Pretrain the Editor

Project page for *Pretrain the Editor: Towards Generalizable Action Editing for Robot Foundation Models*. All assets load locally. Open `index.html` in a browser (it works when
opened as a local file), or serve the folder with any static server, for
example `python3 -m http.server` in this directory.

## Layout

```
index.html              the page, written by hand; values and charts sit in slots
assets/css/site.css     one light-theme stylesheet, no external requests
assets/fonts/           self-hosted OFL fonts (Inter Variable, IBM Plex Mono) and SOURCES.md
assets/js/site.js       enhancements only (clips, tabs, tooltips, recipe highlight, copy)
assets/charts/*.svg     the charts as stand-alone files
assets/img/             paper teaser, system figure, poster frames, thumbnails
assets/img/logos/       institution logos and SOURCES.md (origin and hash of each)
assets/video/           the ten replay clips, copied unchanged
assets/showcase/        synchronized silent excerpts and final-frame posters
data/showcase.json      source and composite hashes for the opening replays
data/site.json          authors, affiliations, logos, links, BibTeX key: edit by hand
data/site_data.json     every number and label shown on the page (generated)
data/ledger.json        for each value: source file, line, matched text (generated)
data/media.json         size and duration of each clip, figure sizes (generated)
build/                  the scripts below
```

## Where the numbers come from

No result number is typed into `index.html`, the charts or the scripts.

1. `build/build_data.py` reads the paper sources (TeX sections, generated
   tables and macros, JSON result files) and one archive of result files
   (RoboTwin correction scaling and the main-camera run of the bounded
   recipe), then writes
   `data/site_data.json` and `data/ledger.json`. Every pattern must match
   exactly once; a pattern that no longer matches stops the script with the
   file and the pattern, so a change in the paper cannot leave a stale number
   on the page. Values that the paper states as a range or a difference are
   recomputed from the table values and recorded in the ledger as derived,
   with their inputs.
2. `build/build_charts.py` draws every chart from `data/site_data.json`.
3. `build/stamp.py` fills the slots of `index.html` in place.

`data/ledger.json` has two parts: `sources` (path inside the paper tree or
`additions:` archive and sha256 of every file that was read) and `values`
(one entry per value).

## Rebuilding after the paper changes

The scripts read the paper from `--paper-root DIR` (`PTE_PAPER_ROOT`) and the
public-additions ZIP or directory from `--additions PATH` (`PTE_ADDITIONS_PATH`).
There are no built-in defaults, and local paths are never written into any
generated file.

```
export PTE_PAPER_ROOT=path/to/the/paper/tree
export PTE_ADDITIONS_PATH=path/to/gae_public_additions_20261125.zip
python build/build_data.py
python build/build_media.py --videos path/to/the/clips   # only when clips or paper figures change
python build/build_showcase.py                  # after any source clip changes
python build/build_charts.py
python build/stamp.py
python build/check_site.py
```

`python build/build_data.py --check` rebuilds in memory, fails if
`data/site_data.json` would change, and reports whether `data/ledger.json` is
current. The scripts need Python 3.10 or later; `build_media.py` also needs
Pillow, `ffmpeg`, `ffprobe` and `pdftocairo`.

If `build_data.py` stops, read the message: it names the source file and the
pattern. Either the paper changed its wording (update the pattern in the
script) or a table changed shape (update the row or column it reads). Do not
work around a failure by typing the value.

If the additions archive is offline and neither B4 nor G4 is changing,
use `python build/build_data.py --published-additions` and repeat with
`--check`. This path checks the archived values and ledger entries against
their pinned digest. It cannot refresh either of those two inputs.
To revise them, supply the original archive and rebuild without this flag.

The plots in `build/transfer.py` use the paper's `transfer_figure.json`
and `transfer_controls.json`. The visual PCA coordinates are for display.
The opening replay and both headline rates use the same direct-action editor
(L1). The shared-task comparison uses the soft-penalty residual editor (L2)
on identical starts. Its two common tasks are a subset of the full source
set. The expanded table keeps all three recipes and their paired base rates.

For the maps, each L2 editor supplies its own source images. The 112-source
L2 editor supplies held-out images and the frozen encoder for both maps.
The pipeline checks the L2 hashes in native_l2.json against shared_sources.json.
All 396 rollouts for the maps are separate from the trials used to score success.
Nearest-source distances use normalized features before projection. Source
pool sizes and training budgets differ. The correction curves use a different
basis for each editor and a separate single pass at full strength.

## Editing the page

The heading, subtitle and metadata come from the two title macros in the paper preamble.
Edit `index.html` directly, then run `python build/stamp.py`. The script only
replaces the content of slots:

- `<span data-v="KEY" data-f="SPEC"></span>`: one value. `KEY` is a dotted
  path in `data/site_data.json`. `SPEC` is the number of decimals (`0` to
  `4`), with `+` for an explicit sign (`+2`) or `a` for the absolute value
  (`a2`); `int` adds thousands separators; `word` spells a small whole
  number. Text values need no `SPEC`.
- `<!--chart:NAME--><!--/chart-->`: a chart with its legend and value table.
- `<!--gen:NAME ARGS--><!--/gen-->`: a generated block. Names: `title`,
  `authors` (author line, affiliations, logos and notes above the paper links), `links`, `teaser`
  (paper Figure 1), `loop` (closed-loop setup diagram), `clip ID`
  (for example `clip c07`), `clips GROUP ID "label" ID "label"` (several clips
  behind one switch), `gallery`, `matters` (the paper's summary table),
  `guide` (one-line answers of the appendix overview), `recipekey`, `bibtex`,
  `sysfig`, `defs`.

Tabs, clip switches and the gallery are one component: a row of links marked
`data-tab` that point at elements marked `data-panel` inside a `data-tabs`
container. Without scripting every panel is visible. A link to a panel's id
(for example `#training-seeds`) opens that panel.

`python build/check_site.py` verifies that the page is up to date, that every
local file and anchor exists, that nothing is loaded from another host, that
no digits were typed outside the slots (names such as L1, R3 or LIBERO-130 are
allowed), that every logo is recorded with its hash, and that no text file
holds an absolute path of a personal machine.

## Filling `data/site.json`

```
{
 "authors": [
  {"name": "Full Name", "affiliations": [1, 2], "url": "", "marks": ["*"]}
 ],
 "affiliations": [
  {"id": 1, "name": "Institution", "logo": "assets/img/logos/file.svg", "logo_alt": "Institution"}
 ],
 "author_notes": ["*Equal contribution"],
 "links": {"arxiv": "https://arxiv.org/abs/2611.38517v1", "arxiv_v2": "soon", "code": "soon", "videos": "#gallery", "bibtex": "#bibtex"},
 "bibtex": {"key": "huang2026pretrain", "year": "2026", "authors": ""}
}
```

- An empty value renders nothing: an author without `url` is plain text, a
  link slot without a URL has no button, an affiliation without `logo` has no
  logo, an empty `authors` list removes the author block.
- `marks` are printed after the affiliation numbers of an author; explain
  each mark in `author_notes`.
- The first available resource is the primary link. Use `"soon"` in
  `links` to display a disabled “Coming soon” button. Replace the status
  with a verified URL when the resource is public. The replay and citation
  links point to sections of the page.
- `bibtex.authors` overrides the author field of the entry; when it is empty
  the names of `authors` are joined with `and`.

Run `python build/stamp.py` after editing the file.

## Logos

`assets/img/logos/SOURCES.md` lists, for every logo, the address it was
retrieved from, the date and the SHA-256 of the stored file. Use official
artwork only, store it unchanged, and add a row for it; `check_site.py`
fails when a logo is not listed with its hash or when an SVG logo holds a
script or an external reference. Logos are shown at one height through
`<img>`, on a light chip in the dark theme.

## Clips and figure

`python build/build_media.py --videos DIR` copies the ten clips named in the
paper's clip table from `DIR` to `assets/video/` without re-encoding, cuts a
poster frame and a thumbnail for each with `ffmpeg`, renders the system figure
from the paper's PDF, and writes `data/media.json`. It stops if a listed clip
is missing or if `assets/video/` holds a clip that the paper does not list.

## Reading path

The opening shows three recoveries by a single editor. The next two views
compare visual coverage and the relationship between offline reconstruction
and closed-loop success. The replay with the mug introduces the scale test.
The live-direction controls, adaptation runs and RoboTwin routing comparison
follow. The task grid, matched controls and gallery remain available without
JavaScript. Each independent evaluation keeps its own denominator.

The arXiv v1 link and BibTeX entry identify the public preprint by its
original title. Keep the project title and the versioned citation distinct
until the revised preprint is public.

## Verification

Run `python build/check_site.py` after stamping. It checks the two films
against their original clips and verifies the labels and outcomes.
In the clean publishing directory, use `python build/check_site.py --public`
to check that no manuscript, archive or platform sidecar is included.
The figure-only rebuild uses build/build_media.py --figures-only.
For the browser checks install playwright-core outside the published files
and set CHROME_PATH to the Chromium executable. Run node build/check_browser.cjs
with the optional path to a local preview. It tests six viewport sizes, motion
preferences, keyboard navigation, the full atlas, references, the gallery and
the static view with JavaScript disabled. After a change to the title,
replay or reference results, run `node build/build_preview.cjs` to refresh the
link preview at `assets/img/pretrain-the-editor.jpg`. The source data are read from the
paper at build time. No external scripts or telemetry run in the browser.

### The expanded checkpoint study

The eight-action panel is generated from the paper's
`research/results/publication/sc_transfer8_dev.csv` and
`research/results/publication/sc_jerk8_dev.csv`. It uses 18 starts on
every source and held-out task. The original three-start source panel is
archived separately. The primary interval resamples tasks and starts
within task. The source record also includes a whole-task sensitivity
check. The motion table covers all four base–editor pairings.

The full eight-action comparison is available by expanding the study in
the detailed experiments section. Keep the source and held-out results together.
Distribute only `index.html`, `assets/` and `data/` in the offline package.
