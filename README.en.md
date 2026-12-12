# reel-system

**Language:** [简体中文](README.md)

reel-system v0.1 is a modular, evolvable foundation for a video design system. It separates explainer-motion color, type, scenes, icons and compliance rules from any one renderer, so the same design can move between engines without dropping its rules.

This is a public repository. It contains no company-specific names, private product names, personal data or secrets. Real brand colors and private lexicons belong in a local `overrides/` directory, which Git ignores.

## Layers

`specs/` says how pictures should behave. `schemas/` holds the JSON Schema that locks file shape. `themes/` holds design tokens. `components/` holds picture parts, and `components/motifs/` holds reusable scene moods. `assets/icons/` is the controlled icon set. `compliance/` holds pluggable rule packs. Renderers connect through an adapter; the contract is in `adapters/`.

Versions follow SemVer. The current release is v0.1.0. Collaboration happens through pull requests. If a large preview ever has to be stored, it goes through Git LFS. Finished `.mp4`, `.mov` and `.webm` files stay out of the repository.

## Check in 30 seconds

```bash
python3 checks/run_all.py
```

Success exits with code 0. The GitHub workflow runs only this command on the free `ubuntu-latest` runner. Video rendering stays on an external bot or a local machine.

## Start here

- Map of the repo: [INDEX.md](INDEX.md)
- Visual rules: [specs/DESIGN.md](specs/DESIGN.md)
- Single entry for AI agents: [specs/AGENTS.md](specs/AGENTS.md)
- Director review: [specs/REVIEW_CHECKLIST.md](specs/REVIEW_CHECKLIST.md)
- Contributing: [CONTRIBUTING.md](CONTRIBUTING.md)

## License

[MIT](LICENSE). The license body stays in the standard English text so hosts can recognize it.
