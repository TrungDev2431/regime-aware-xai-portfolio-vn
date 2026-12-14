# Repository cleanup and acceptance

15 December 2026 · integration/full-research-pipeline · baseline 101cba6aac3c7e04f0ef97c5ab828fd360e953d4

## Recovery boundary

The starting Git status was clean, including untracked paths. The annotated local tag `research-pre-cleanup-101cba6` preserves tracked content. Before removals the custodian workspace received a separate private checkpoint under `~/.local/share/vnresearch/101cba6/`. Its inventory records file sizes, SHA-256 digests, directory paths, branch heads and Git status. The compressed archive contains one object per unique digest for 7,852 local study paths. A complete decompression and hash pass verified the archive. To restore a private file, look up its original digest in inventory.json and extract that digest from objects.tar.zst in a separate authorized directory. Neither archive nor source payloads belong in Git.

## Measurement

|Study tree|Before|After|
|---|---:|---:|
|Files|8,314|7,426|
|Directories below root|551|487|
|Tracked files|371|313|
|Ignored study files|7,943|7,113|
|Logical bytes across paths|4,151,865,271|3,762,694,930|

Counts exclude Git internals and the unchanged active environment of 18,157 files, 1,797 directories and 826,234,060 logical bytes. The private backup is outside the tree. Logical lengths are comparable across snapshots. After accounting for shared experiment files the retained tree represents 3,624,183,701 bytes of file content by inode, excluding filesystem overhead and compression. The numbers describe the working tree, without implying an equivalent increase in free disk space.

The [file decisions](FILE_CLEANUP_MANIFEST.csv) record 954 retired paths, 225 shared copies and 67 removed directories. There are 66 new paths and three new directories. Directory sizes include descendants and must not be added to file sizes. The [final register](FINAL_ARTIFACT_MANIFEST.csv) lists each tracked file except itself and groups private files by source or run. A group digest hashes the concatenation of each SHA-256 hex digest, two spaces, relative POSIX path and LF in path order. Git records the register itself.

## Decisions and recovery keys

- Removed 487 byte-identical duplicates, 248 obsolete files, 90 temporary files and 91 cache files. Consolidated another 38 old paths, including 32 unchanged full-study CSV tables and six legacy publishing sources. A further 225 identical experiment copies now share 138,511,229 bytes through hard links. Required run paths and content hashes remain intact. Use fresh destinations for future fits. The CLI detaches shared files before writes. Never edit archived run files in place.
- Replaced layered Markdown and Pandoc publishers, four paper editions, four decks and partial summaries with the article and Beamer sources. The two trace stages retain the calculations previously coupled to publication. One publication index supports the dashboard, tests and independent checks. The three dashboard entry points share the same study and separate the controls from issuer recovery.
- Consolidated status reports, handoffs and planning notes into the README, study guides and verification map. Retained original design documents, prespecified protocols, branch evidence, decision history, original and staged input matrices, failed-run diagnostics, excluded disclosure evidence, annual attribution, negative controls and the full experiment register. Historical logs refer to the files in their original checkpoints.
- Preserved every raw contributor snapshot, the 104 manifest-listed Alpha inputs and accompanying README, request records, 426 distinct financial PDFs, usable OCR evidence and the original data gates. Only regenerated caches, redundant macro checks and superseded first-pass OCR crops left the local data tree. The content-addressed backup retains the rejected FPT fit. Distinct source paths required for contributor and vendor hash checks remain independent.
- Removed obsolete publishing dependencies from direct requirements and declared joblib, Pillow and the pytest extra. Kept the exact numerical lock, including transitive and historical packages, and the six hash-pinned processing sources. Historical extension checks validate retired publishing and CLI source hashes against the baseline commit. They continue to require the exact current numerical sources and artifacts.

For **checkpoint** use the original Git tag. For **private backup** use the archive above. **Same bytes** identifies an existing copy. **Automatic** denotes disposable tool caches. For **core**, **full** or **smoke**, use the frozen inputs and `python -m src.vnresearch run-robustness --config MODE --output NEW --refit` with the lower-case mode and an absent output name. These commands reproduce scientific products. Runtime metadata and failed historical executions require the checkpoint. **Replay** refers to the exact stage commands in the [reproduction guide](../REPRODUCIBILITY.md). **Publish** uses `python scripts/publish.py --refresh` with replay-full. **Macro** uses `python -c 'from scripts.remaining_inputs import check_macro; check_macro()'` with the original external inputs. The comparison now uses a temporary directory.

## Acceptance

[Verification record](evidence/publication-verification.log) · [Manuscript and question map](MANUSCRIPT_VERIFICATION.md)

- The isolated data rebuild matched all 936 input, six processing and 14 product hashes. Both request registers matched their complete object stores. All remaining experiment files matched their pre-cleanup hashes.
- Fresh smoke verification passed 23 paths and 2,633 trade rows. The fresh full refit matched all 24 replay comparisons. Independent verification reproduced five primary metrics rows, 25 paired contrasts and both endpoints, including weak and adverse results. The sensitivity replay matched 25 files. The four-issuer replay matched 11 decoded outputs. All 12 external series checks passed.
- The full suite passed 113 tests, retaining the earlier 112 and adding a publication integrity test. Streamlit interaction checks passed. The loopback home and health endpoints both returned HTTP 200. Two repeated builds gave identical PDF and chart hashes in this environment. All 14 article pages and 11 slides were visually reviewed.
- No primary numerical conclusions changed. The manuscript records HMM likelihood warnings for the 2019 three-state and 2023 expanded fits. The [limitations](../LIMITATIONS.md) remain material. The repository is ready for independent scientific audit. The unconfirmed byline and affiliation must be completed before submission.
