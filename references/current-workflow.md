# Current Workflow Details

Use this file when implementing or patching a Pixiv card. The entry `SKILL.md` contains the contract; this file gives the practical shape.

## Project Shape

```text
[作者]作品名/
├── build.py
├── image.png
├── 世界观梗概.md
├── 剧情梗概.md
├── 女角色介绍.md
├── world/
│   ├── 女主名-信息.json
│   └── 男主名-信息.json
└── 开局/
    ├── 01_xxx.md
    └── ...
```

Openings may be nested by chapter; collect them with deterministic `os.walk` sorting.

## First Message

```python
PLACEHOLDER = "<开局面板>"
first_mes = "请在下方面板中选择章节开局，编辑玩家角色设定，然后点击「开始游戏」。\n" + PLACEHOLDER
```

The fenced `html` panel lives in the render regex `replaceString`, not in `first_mes`.

## Panel Regex Scripts

```python
regex_scripts = [
    {
        "id": "Card-Panel-Render",
        "scriptName": "【作品简称】开局面板",
        "findRegex": PLACEHOLDER,
        "replaceString": panel_html,
        "trimStrings": [],
        "placement": [2],
        "disabled": False,
        "markdownOnly": True,
        "promptOnly": False,
        "runOnEdit": True,
        "substituteRegex": 0,
        "minDepth": None,
        "maxDepth": 1,
    },
    {
        "id": "Card-Panel-Hide",
        "scriptName": "【作品简称】隐藏开局面板（仅提示词）",
        "findRegex": PLACEHOLDER,
        "replaceString": "",
        "trimStrings": [],
        "placement": [2],
        "disabled": False,
        "markdownOnly": False,
        "promptOnly": True,
        "runOnEdit": True,
        "substituteRegex": 0,
        "minDepth": None,
        "maxDepth": None,
    },
]
```

Status cards append one more display-only regex for `[CARD_STATUS]...[/CARD_STATUS]`.

## Panel JS Shape

- `OPENINGS = [{id,title,body,stage_key,opening_key,next_stage,next_title,maleNames,femaleNames,...}]`
- `CHAPTERS = [{name,min,max}]`
- `PLAYER_INFO_MAP = {original,male,female}`
- `VP_MAP` maps configured names to runtime-built `<user>`.
- `startGame()` applies viewpoint replacement, appends hidden stage/status blocks, and writes message 0.
- `goBack()` restores the saved original greeting from iframe memory.

Runtime-built user tag:

```javascript
const U = String.fromCharCode(60) + "user" + String.fromCharCode(62);
```

Entity-safe escaping:

```javascript
function escH(s){
  var A = String.fromCharCode(38);
  return String(s)
    .split(A).join(A+"amp;")
    .split("<").join(A+"lt;")
    .split(">").join(A+"gt;")
    .split('"').join(A+"quot;");
}
```

Viewpoint replacement:

```javascript
function applyVp(text, vp){
  const m = VP_MAP[vp] || {};
  let r = String(text || "");
  for (const k of Object.keys(m).sort((a,b)=>b.length-a.length)) {
    r = r.split(k).join(m[k]);
  }
  return r;
}
```

Player preset switching:

```javascript
function isPresetInfo(v){
  v = (v || "").trim();
  return v === "" || Object.values(PLAYER_INFO_MAP).some(p => p.trim() === v);
}
function setViewpoint(vp){
  currentVp = vp;
  const ta = document.getElementById("playerInfo");
  if (ta && isPresetInfo(ta.value)) ta.value = PLAYER_INFO_MAP[vp] || PLAYER_INFO_MAP.original;
  updateUI();
}
```

Opening rows should render the row number/code plus `o.title` only. Keep body text inside `OPENINGS` for message-0 writing, not for list summaries.

## World Book

Use `snake_case` entry fields. Every entry has `comment`, `keys`, `content`, `constant`, and insertion metadata.

Recommended order:

1. constant behavior and control entries
2. character profiles
3. stage/plot-node strong-link entries
4. ordinary setting/place/term entries
5. opening strong-link entries

Control entries for staged cards:

- `★核心设定·演出守则`
- `★剧情发展指导·目录`
- `★当前状态·开局阶段键`
- `★阶段人设控制`
- `★阶段推进控制`
- `★状态栏输出与章节选择快捷回复` when status UI exists

Stage entry header:

```text
{
【阶段选择性主体说明】
主体角色：...
当前动作：...
阶段边界：...
递归策略：本条只锁定当前阶段，不通过条目正文继续触发其他阶段键。

【阶段剧情约束】
...
}
```

## Status Bar

The status block is machine-readable UI data:

```text
[CARD_STATUS]
stage: R4
stage_key: [[CARD_STAGE:R4]]
opening_key: [[CARD_OPENING:R4]]
title: ...
next_stage: R5
next_title: ...
can_advance: true
[/CARD_STATUS]
```

The third regex renders a status UI with:

- current stage
- default next stage
- dropdown target
- `下一章 ▶`
- `跳到选中 ▶`

Button prompts should include:

```text
【阶段推进确认】
请从当前剧情快进到：...
目标阶段键：[[CARD_STAGE:...]]
目标开局键：[[CARD_OPENING:...]]
```

The world book should state that status data is not narrative and that the model stays in the current stage until this confirmation appears.

## Release Outputs

Each version folder should contain the PNG and, when the project uses them, `说明.md`, `handoff.md`, and `开局来源对照.json`.

