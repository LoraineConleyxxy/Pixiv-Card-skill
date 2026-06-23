---
name: sillytavern-pixiv-card
description: Convert downloaded Pixiv novel TXT files into immersive SillyTavern PNG character cards, preferably chara_card_v3. Use when user asks to make a character card, tavern card, 角色卡, or "pack into a card" from a Pixiv novel. Also use when user wants to extract openings (开局), create world book entries, add stage/next-chapter controls, or draft a release intro for a Pixiv card.
---

# SillyTavern Pixiv Card Maker

Build one `chara_card_v3` PNG from a Pixiv novel, with a 酒馆助手 multi-opening panel, viewpoint switching, source-based long openings, layered world book, optional stage/status controls, and synchronized visible version metadata.

## Implementation Pattern References

This public package intentionally does not include private card projects,
downloaded Pixiv texts, generated character PNGs, or local machine paths.
When applying the skill, inspect the target card project and use its local
`build.py`, `world/*.json`, opening drafts, and version folders as the
implementation reference.

## Read As Needed

- Implementation details: [current-workflow.md](references/current-workflow.md)
- PNG/panel verification and live debugging: [verification.md](references/verification.md)
- Forum/release intro style: [release-copy.md](references/release-copy.md)

Read only the reference file needed for the current task. For normal card creation or card modification, start with this `SKILL.md`, inspect the target project, then read `current-workflow.md` only if implementation details are needed.

## Build Workflow

1. Read the full TXT/EPUB, including ending and metadata.
2. Extract 15-40+ source-based openings from original scenes where the novel supports them.
3. Build one PNG with a panel selector: `first_mes` is a short prompt plus `<开局面板>`.
4. Store the panel HTML in one display-only regex and hide the placeholder from prompts with one prompt-only regex.
5. Put full opening bodies in `OPENINGS`; the iframe JS applies viewpoint replacement and writes the selected story to message 0 with `setChatMessages`.
6. Write `世界观梗概.md`, `剧情梗概.md`, `女角色介绍.md`, `world/*.json`, cover image, and `build.py`.
7. Build a layered world book: constant behavior anchor, green character profiles, green terms/places, then stage/opening strong-link entries when needed.
8. Add stage/status controls only when useful: hidden stage/opening markers plus a third display-only status regex with two safe buttons.
9. Bump all visible version surfaces and write version docs/source trace.
10. Parse the built PNG and verify the actual imported content, not just `build.py` output.

## Card Contract

- `spec="chara_card_v3"` and one generated PNG per version.
- `first_mes` stays tiny: one instruction line plus `<开局面板>`, no fenced HTML.
- `alternate_greetings=[]`.
- Base card has 2 regex scripts; status-bar card has 3.
- Regex scripts use camelCase fields and `placement:[2]`.
- Render regex is display-only (`markdownOnly:true`) and contains fenced `html` with `<body>`.
- Hide regex is prompt-only (`promptOnly:true`) and replaces the placeholder with `""`.
- The panel uses `OPENINGS`, `VP_MAP`, `PLAYER_INFO_MAP`, `startGame()`, `setChatMessages`, and optional `goBack()`.
- Opening list rows are compact and title-only by default: row number/code plus `o.title`, no generated summary field.
- Panel source assembles the user tag at runtime: `String.fromCharCode(60)+"user"+String.fromCharCode(62)`.
- Panel source avoids literal HTML entities such as `&quot;`, `&lt;`, `&gt;`, `&amp;`.

## Opening Rules

- Openings come from the original novel text, not a plot outline.
- Aim for 1000-2000 tokens per major opening when source material exists.
- Use the original prose, dialogue, sensory details, scene rhythm, and emotional beats as the base.
- Allowed edits: Chinese smoothing, POV conversion, continuity glue, viewpoint name replacement, age-wording cleanup, trimming repetition.
- Keep third-person narration: `她/角色名`, not `你`.
- Start directly inside the scene, at a playable frozen moment.
- Use natural age wording. Remove underage-coded descriptors such as `高中生/未成年/幼女/十二三岁/学生妹/外表不过...`; avoid repeatedly inserting `成年人/成人/已成年`.
- Write a version-local source trace such as `更新vX/开局来源对照.json`.

## World Book Contract

- Put broad world/plot/character summaries in `description` and `personality`; keep the world book layered and on-demand.
- `token_budget` should be about `2500` or higher for large cards.
- Every entry has `comment`; SillyTavern displays `comment` as the world-info title.
- Entry content uses `{...}` and starts with an internal heading such as `【核心设定】` or `【角色档案·Name】`.
- Constant entries cover behavior and narrative control: `★核心设定·演出守则`, `★剧情发展指导·目录`, `★当前状态·开局阶段键`, `★阶段人设控制`, `★阶段推进控制`; add `★状态栏输出与章节选择快捷回复` when status UI is enabled.
- Green character entries key on character names/aliases and contain real profiles: appearance, personality, relationship dynamics, stage boundaries, and OOC guardrails.
- Stage/opening entries use namespaced keys like `[[CARD_STAGE:R4]]` and `[[CARD_OPENING:R4]]`, state主体角色/current action/stage boundary, and sit after character profiles in insertion order.
- Marker-triggered entries set `exclude_recursion=True`, `prevent_recursion=True`, `delay_until_recursion=False`; the character book normally uses `recursive_scanning=False`.

## Status / Next Chapter

Use the status bar when the card needs chapter controls.

- Keep it in a third display-only regex for `[CARD_STATUS]...[/CARD_STATUS]`.
- Build complete status tags at runtime in JS so the status regex cannot replace the panel source.
- Render current stage, default next stage, dropdown target, `下一章 ▶`, and `跳到选中 ▶`.
- Buttons fill or copy a `【阶段推进确认】` prompt containing target `stage_key` and, when available, target `opening_key`.
- The model stays locked to the current `stage/stage_key/opening_key` until the user sends an explicit confirmation.
- Replies end inside the current scene: no chapter closure, no automatic scene transition, no silent jump to the next stage.

## Viewpoint Rules

- Use `PLAYER_INFO_MAP` with distinct `original`, `male`, and `female` presets.
- Switch the player-info textarea when the user has not edited it.
- Use `<user>` as the replacement target.
- Sort replacement names by length descending.
- Male viewpoint collapses the male lead plus configured named male NPCs into `<user>` when the card design treats the player as the only male actor.
- Female viewpoint collapses the configured heroine name(s) into `<user>`.
- Apply viewpoint replacement to opening bodies, status titles, next-stage titles, dropdown labels, and generated button prompts.
- Gate male NPC profile entries so they do not auto-send in male view when those NPCs have been collapsed into `<user>`.
- Preserve surname-only family/place references when they are not meant to become the player.

## Versioning

Every shipped change gets a new visible version. Update together:

- output directory and filename, e.g. `更新v1.8/作品名_v1.8.png`
- `data.name`, e.g. `作品名 v1.8`
- `data.character_book.name`, e.g. `作品名 世界书 v1.8`
- `data.character_version`
- first line of `creator_notes`
- a plain tag such as `v1.8`
- `说明.md`, `handoff.md`, and `开局来源对照.json` when present

## Minimum Verification

Run the bundled validator first:

```bash
python3 scripts/verify_pixiv_card.py /path/to/card.png \
  --version X.Y --expect-statusbar --expect-two-buttons
```

Then check what the task touched:

- `python3 -m py_compile build.py`
- PNG `spec`, `character_version`, regex count, regex camelCase, `placement:[2]`
- `first_mes` tiny and placeholder-only
- render regex contains `<body>`, `OPENINGS`, `VP_MAP`, `startGame`, `setChatMessages`
- panel script passes `node --check`
- no literal `<user>` or HTML entity appears in panel source
- opening list count equals source openings
- male/female viewpoint simulation removes configured names in bodies and visible status strings
- source audit spot-checks several openings against TXT/EPUB
- stage entries have subject/action headers and recursion guards
