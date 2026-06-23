# Verification And Debugging

Use this when a built card fails to import, the panel does not render, buttons are dead, or the user is testing in live SillyTavern.

## PNG Checks

Parse the PNG itself, not just generator output:

- tEXt `chara` exists and decodes to JSON.
- `spec=chara_card_v3`.
- `data.character_version` equals the shipped version.
- `data.name`, `data.character_book.name`, `creator_notes`, and tags expose the same version.
- `first_mes` is short and contains `<开局面板>`.
- `alternate_greetings=[]`.
- Regex count is 2 for base panel or 3 for status cards.
- Regex keys are camelCase.
- Every regex includes `placement:[2]`.
- Base panel regexes both use `findRegex == "<开局面板>"`.

## Panel Checks

Render regex `replaceString` should contain:

- fenced `html`
- `<body>`
- `OPENINGS` with non-empty `body`
- `VP_MAP`
- `PLAYER_INFO_MAP`
- `applyVp`
- `startGame`
- `setChatMessages`

Extract the `<script>` and run `node --check`.

Also simulate SillyTavern preprocessing:

- HTML entities may be decoded before iframe execution.
- Literal `<user>` may be substituted before iframe execution.

Panel source should contain no literal `<user>` and no literal `&amp;`, `&lt;`, `&gt;`, or `&quot;`.

## Offline Browser Check

Extract the render-regex HTML into a temporary file and open it with headless Chrome. Confirm:

- opening row count equals `len(OPENINGS)`
- viewpoint buttons change visible state
- player-info preset changes only when the textbox still contains a preset
- selecting an opening and calling `startGame()` writes the expected story, hidden keys, status block, and player info

## Source Audit

Spot-check several `开局/*.md` files against the original TXT/EPUB:

- opening body is adapted source prose, not a summary
- major openings are near 1000-2000 tokens when source material exists
- no underage-coded descriptors remain
- viewpoint replacement does not create broken family/place references

## Viewpoint Audit

Simulate `applyVp` across:

- all opening bodies
- status titles
- next-stage titles
- dropdown labels
- generated button prompts

Male view should remove configured male lead/NPC names. Female view should remove configured heroine names. Intentional surname-only family/place strings may remain.

## World Book Audit

Check:

- `token_budget >= 2500`
- all entries have `comment`
- all setting/persona/control entries use `{...}` with internal headings
- green entries have `keys`
- stage/opening entries use namespaced keys
- marker-triggered entries have `exclude_recursion=True`, `prevent_recursion=True`, `delay_until_recursion=False`
- `recursive_scanning=False` unless the card has a specific reason

## Live SillyTavern Debugging

If the panel renders but the list is blank, inspect the 酒馆助手 iframe script:

```javascript
const doc = document.getElementById("TH-message--0--0").contentDocument;
const scriptText = doc.querySelector("script").textContent;
new Function(scriptText);
```

Common symptoms:

- syntax error before rendering: the whole script failed
- chapter tabs show but opening rows are blank: a helper such as `escH` is missing or throws
- old behavior after reimport: the active chat still contains the old message 0; start a fresh chat
- huge row text: a global `.title` CSS rule is affecting row title spans

If browser inspection is needed, use the browser/profile where the target
SillyTavern session is actually logged in and confirm the active tab first.
