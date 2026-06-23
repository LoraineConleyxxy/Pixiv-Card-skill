# Pixiv-Card-skill

Codex skill for turning downloaded Pixiv novel material into SillyTavern
`chara_card_v3` PNG character cards with multi-opening panels, viewpoint
switching, layered world books, optional status controls, and validator checks.

## Contents

- `SKILL.md`: main skill contract and workflow.
- `references/current-workflow.md`: implementation shape for card projects.
- `references/verification.md`: PNG, panel, viewpoint, and world book checks.
- `references/release-copy.md`: short public release-copy template.
- `scripts/verify_pixiv_card.py`: offline PNG/card validator.

## Notes

This repository intentionally excludes private card projects, generated cards,
downloaded source novels, and local machine paths. Keep source texts and built
PNG cards outside this repository unless you have a separate reason and right to
publish them.

Run the validator from the repository root:

```bash
python3 scripts/verify_pixiv_card.py /path/to/card.png --version X.Y
```
