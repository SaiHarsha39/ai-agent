# 🔬 Revamp Agent — Walkthrough

A step-by-step guide to installing, configuring, and running the Revamp Agent.
By the end you'll be asking questions over your own documents and getting
**cited, verified answers**.

> The examples below use the built-in sample knowledge base — a fictional
> company profile — but the agent works with **any** `.txt`, `.md`, or `.pdf`
> documents.

---

## Step 1 — Get an API key

The agent needs **one** API key. It auto-detects what you have:

| Key | Used for | Where to get it |
|---|---|---|
| **OpenAI** (recommended, enough on its own) | Embeddings (retrieval) + GPT answers | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) → **Create new secret key** |
| **Anthropic** (optional) | Claude answers (preferred if present) | [console.anthropic.com](https://console.anthropic.com/) → **API Keys** → **Create Key** |

An OpenAI key alone runs the whole thing. The key looks like `sk-...`; copy it
somewhere safe — you'll paste it in Step 3.

> 💡 You need credit on the account. Cost is tiny — indexing a small document
> set and asking a few questions is a fraction of a cent.

---

## Step 2 — Install

```bash
cd revamp-agent
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Requires **Python 3.9+**.

---

## Step 3 — Add your API key

Copy the example env file and paste your key into it:

```bash
cp .env.example .env
```

Open `.env` in any editor and fill in the key(s) you have:

```ini
OPENAI_API_KEY=sk-your-real-key-here
# ANTHROPIC_API_KEY=sk-ant-...   # optional
```

Placeholders are ignored, so leaving a line unfilled is fine. Your `.env` is
git-ignored — your key will never be committed.

---

## Step 4 — Start the app

```bash
streamlit run app.py
```

It opens at **http://localhost:8501** with three tabs:

- **💬 Ask** — type a question and get a cited, verified answer.
- **📁 Knowledge base** — see, add, and clear the loaded documents.
- **⚙️ Settings** — see which API keys were detected and pick the answer model.

On first launch the sample company profile is loaded automatically; the
Settings tab shows a green ✅ next to whichever API key it detected.

---

## Step 5 — Manage documents

In the **Knowledge base** tab, upload one or more `.txt`, `.md`, or `.pdf`
files and click **➕ Add to knowledge base**. The index rebuilds automatically.

- **🗑️ Clear all** wipes every document to start fresh.
- **↩️ Load samples** restores the built-in sample profile.

The line under the question box in the Ask tab confirms what's running, e.g.
*retrieval: OpenAI text-embedding-3-small · answers: GPT (OpenAI) · 12 chunks
from 1 documents*.

---

## Step 6 — Ask questions and get cited answers

In the **Ask** tab, type a question and press **🔍 Ask**. The agent retrieves
the most relevant passages, writes an answer, and **cites every claim** with
`[S#]` markers that map to the passages shown below the answer.

Try, with the sample knowledge base:

- *Who founded Helios Renewables and when?*
- *What was the company's largest single rooftop installation?*
- *What are the company's sustainability targets?*

Notice the green **✔ ANSWER FOUND IN SOURCES** badge, the **`S#` citation
chips**, and **"✅ all citations verified"** — the agent checked that every
citation points at a passage it actually retrieved (no fabricated sources).

---

## Step 7 — Honest refusal (the important part)

Ask something the documents **don't** contain — e.g. *"What is the CEO's annual
salary?"* Instead of guessing, the agent shows the amber
**✖ NOT IN SOURCES — declined to guess** badge and answers
*"I could not find … in the provided sources."* That refusal is what makes the
answers trustworthy.

---

## Prefer the command line?

No GUI needed — the same engine runs from the terminal:

```bash
# Ask one question (auto-detects your keys):
python ask.py "Who founded Helios Renewables and when?" --sources data/kb

# Answer a whole file of questions and save them:
python ask.py --batch data/questions.txt --out samples/answers.md
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| "OPENAI_API_KEY is not set" | Make sure `.env` has your real key (not the placeholder) and you saved it. |
| Settings tab shows ⚪ for both keys | The key wasn't detected — check for typos or extra spaces in `.env`. |
| `streamlit: command not found` | Activate your virtualenv and re-run `pip install -r requirements.txt`. |
| Answers seem wrong | Check the **Retrieved passages** panel — the answer only uses what was retrieved. |

That's it — you now have a working, citation-verified research agent over your
own documents. For the design details, see [`README.md`](README.md) and
[`docs/RETRIEVAL.md`](docs/RETRIEVAL.md).
