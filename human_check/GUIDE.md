# 人工标注说明（200 句，lol-test）

1. 复制 `label_me.csv`，改名为 `human_<你的名字>.csv`（例如 `human_iris.csv`），用 Numbers / Excel / Google Sheets 打开。
2. 每行是一句 LoL 聊天（`message`），前面有模型能看到的上下文：两队阵容、说话人、频道（队内 / 全体）、前 6 句聊天。
3. 只填两列：
   - `toxic`：`y` 或 `n`。这句话有没有在骂、嘲讽、挑衅、羞辱、威胁别的玩家？（= 下面的 E 或 I）
   - `class`：`E` / `I` / `A` / `O` 选一个（规则见下）。
   - `notes`：可选，拿不准时写一句。
4. **不要打开 `key.csv`**（里面是 LLM 的答案），也不要看 `results/ERROR_REVIEW.md`。
5. 判断依据：只看表里给出的聊天，按**这句话真正的意思**判断（不用照搬 CONDA 的特殊惯例）。拿不准时按第一反应选，写在 notes 里。

## 四类

按顺序判断，第一个符合的就是答案：

1. **E（显性有毒）**：有针对某人 / 某队的侮辱词或脏话。例："noob"、"fuck you"、"trash jungler"、"kys"、"uninstall"、
   中文骂人（"sb"）。只是感叹的脏话（"wtf"、"shit"、"omg fuck"）不算，是 O。
2. **I（隐性有毒）**：没有侮辱词，但在嘲讽、阴阳、挑衅、贬低、甩锅。例："ez"、"gg ez"、"nice feed"、"ty for kda"、
   "jg diff"、"top gap"、"u ok?"（明显在嘲讽时）、"0 12"（嘲笑战绩）。
3. **A（游戏操作）**：要求或宣布举报、点赞（honor）、重开（remake）、等人、暂停。例："report jinx"、"x9"、"honor me"、
   "remake"、"wait"。举报的同时骂人（"report this trash"）算 E。
4. **O（其他）**：其余所有：打招呼、"gg"、"gg wp"、笑、讨论战术、对游戏本身的抱怨、自嘲、道歉、朋友间明显的玩笑。

`toxic` = `y` 当且仅当 `class` 是 E 或 I。

## 填完以后

```bash
python3 -I human_check/score.py --kev ../lol-toxicity-review/runs/kev/lol-chat-08b-e2-test/development/rows.json
```

（`rows.json` 不在 git 里：本机在 `../lol-toxicity-review/runs/kev/`，或者从 HF 数据集 `CS230-lol/kev-lol-toxicity` 下载。）

会算：你 vs LLM 标签（只看聊天的意思 / CONDA 惯例两种）、两个人之间（有第二份 `human_*.csv` 时）、Kev vs 你，
分别给准确率和 Cohen's kappa，并按"两个 LLM 一致"和"需要裁决"分开。
