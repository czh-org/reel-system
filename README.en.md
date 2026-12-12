# reel-system

**Language:** [简体中文](README.md)

reel-system v0.2 is a modular, evolvable video design system. It separates explainer-motion color, type, scenes, icons and compliance rules from any one renderer, so the same design can move between engines without dropping its rules. v0.2 adds a runnable Python reference adapter and light/dark contact sheets.

This is a public repository. It contains no company-specific names, private product names, personal data or secrets. Real brand colors and private lexicons belong in a local `overrides/` directory, which Git ignores.

## Layers

`specs/` says how pictures should behave. `schemas/` holds the JSON Schema that locks file shape. `themes/` holds design tokens. `components/` holds picture parts, and `components/motifs/` holds reusable scene moods. `assets/icons/` is the controlled icon set. `compliance/` holds pluggable rule packs. Renderers connect through an adapter; the contract is in `adapters/`.

Versions follow SemVer. The only copy is the root `VERSION` file, currently v0.2.1. Collaboration happens through pull requests. The reference contact sheets are WebP files under 256 KiB. If a larger preview ever has to be stored, it goes through Git LFS. Finished `.mp4`, `.mov` and `.webm` files stay out of the repository.

## Check in 30 seconds

```bash
python3 checks/run_all.py
```

Success exits with code 0. The reference adapter also has a smoke test:

```bash
python3 adapters/python-pillow/smoke_test.py
```

The GitHub workflow runs the structural check and then this short smoke test on the free `ubuntu-latest` runner. Full-length renders stay on an external bot or a local machine. Contact sheets live in [golden/](golden/README.md). The reference adapter is [adapters/python-pillow](adapters/python-pillow/README.md).

## Start here

- Map of the repo: [INDEX.md](INDEX.md)
- Visual rules: [specs/DESIGN.md](specs/DESIGN.md)
- Single entry for AI agents: [specs/AGENTS.md](specs/AGENTS.md)
- Director review: [specs/REVIEW_CHECKLIST.md](specs/REVIEW_CHECKLIST.md)
- Contributing: [CONTRIBUTING.md](CONTRIBUTING.md)

## License

[MIT](LICENSE). The license body stays in the standard English text so hosts can recognize it.
