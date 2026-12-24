# reel-system

**Language:** [简体中文](README.md)

reel-system is a video design system for explainer videos. It keeps the color, type, scenes, icons and compliance rules of explainer visuals in files that no single renderer owns. Each renderer reads these files through one shared contract, so you can change renderers without rewriting the rules. The current version is v0.3.0. The repository has three public themes, two runnable adapters (Python with Pillow, and HTML/SVG with headless Chrome), and three contact sheets.

This is a public repository. It contains no company-specific names, private product names, personal data or secrets. Real brand colors and private lexicons belong in a local `overrides/` directory, which Git ignores.

## Layers

`specs/` says how pictures should behave. `schemas/` holds the JSON Schema that locks file shape. `themes/` holds design tokens. `components/` holds picture parts, and `components/motifs/` holds reusable scene moods. `assets/icons/` is the controlled icon set. `compliance/` holds pluggable rule packs. Renderers connect through an adapter; the contract is in `adapters/`.

Versions follow SemVer. The only copy is the root `VERSION` file, currently v0.3.0. Collaboration happens through pull requests. The reference contact sheets are WebP files under 256 KiB. If a larger preview ever has to be stored, it goes through Git LFS. Finished `.mp4`, `.mov` and `.webm` files stay out of the repository.

## Check in 30 seconds

```bash
python3 checks/run_all.py
```

Success exits with code 0. Each adapter has its own smoke test:

```bash
python3 adapters/python-pillow/smoke_test.py
node adapters/html-svg-chrome/smoke_test.mjs
```

The `html-svg-chrome` smoke test needs `npm install` in `adapters/html-svg-chrome/`, plus Chrome or Chromium and FFmpeg on your machine. The GitHub workflow runs the structural check and then the `python-pillow` smoke test on the free `ubuntu-latest` runner. Full-length renders stay on an external bot or a local machine. Contact sheets live in [golden/](golden/README.md). The adapters are [adapters/python-pillow](adapters/python-pillow/README.md) and [adapters/html-svg-chrome](adapters/html-svg-chrome/README.md).

## Start here

- Map of the repo: [INDEX.md](INDEX.md)
- Visual rules: [specs/DESIGN.md](specs/DESIGN.md)
- Single entry for AI agents: [specs/AGENTS.md](specs/AGENTS.md)
- Director review: [specs/REVIEW_CHECKLIST.md](specs/REVIEW_CHECKLIST.md)
- Contributing: [CONTRIBUTING.md](CONTRIBUTING.md)

## License

Copyright (c) 2026 Eric Chu

Starting from v0.3.0, this repository is licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0). Versions v0.2.2 and earlier remain under the MIT License as originally published.

When you use, modify or redistribute this repository under AGPL-3.0, keep the copyright notice and the attribution to Eric Chu. If you modify it and let users interact with it over a network, AGPL-3.0 requires you to offer those users the corresponding source of your modified version.

If you need to use this repository commercially or in closed-source software without the obligations of AGPL-3.0, a separate commercial license is available. Contact [@whereseric](https://github.com/whereseric) on GitHub. See [NOTICE](NOTICE) for the attribution and licensing notice.
