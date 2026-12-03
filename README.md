# ADEQ example agent

A small, runnable example of the ADEQ method for the [Google Agent Development Kit](https://google.github.io/adk-docs/) (ADK). It accompanies the MethodsX article on ADEQ and shows what the article calls the fixed core of the prompt: the four steps, the hidden state tag and the stored 1 to 5 self-score.

The organisation, persona and variables in this example are **fictional** (Harbor Works, "Sam", three variables). It is not a deployment from the study and holds no participant data.

## What it does

For each variable the agent runs four steps, one question per turn:

| Step | What the agent asks |
|---|---|
| **A**nchor | One specific moment the person can picture. |
| **D**eepen | What exactly happened: who, what was done or said. |
| **E**licit | What the moment meant to the person, in their own reading. |
| **Q**uantify | A 1 to 5 rating of the variable, given with buttons. |

After the rating the model adds a hidden `<state>` tag, for example:

```
<state>{"Tag": "QUANTIFY_V1", "V1_self": 4, "V1_narrative": "..."}</state>
```

The callback in [`example_org/agent.py`](example_org/agent.py) removes the tag before the participant sees the reply and appends it to a local file, `logs/sessions.jsonl`. One line per turn, so each rating stays linked to the narrative that produced it.

## Files

| File | Role |
|---|---|
| [`example_org/agent.py`](example_org/agent.py) | The conversation design (`INSTRUCTION`, **the part you edit**), the rating-button tool and the callback. |
| [`adeq_state.py`](adeq_state.py) | Parses the state tag and writes the log. No ADK import. |
| [`main.py`](main.py) | Serves the ADK web interface and API. |
| `tests/` | Checks on the parser, the callback and the prompt structure. No API key needed. |

## Run it

Python 3.11 or newer.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # add your Gemini API key (Google AI Studio)
adk web                       # ADK developer UI at http://localhost:8000, pick "example_org"
# or
uvicorn main:app --port 8080  # same agent behind the API, web UI at http://localhost:8080
```

Session logs are written to `logs/sessions.jsonl`. The folder is git-ignored. Real participant text must never be published.

## Adapt it to your organisation

1. Copy `example_org/` to a new folder, for example `my_org/`, and set `AGENT_NAME` in its `agent.py`.
2. In `INSTRUCTION`, change the persona, organisation, anonymity text and base knowledge.
3. Change the variables. For each one keep the same block: Anchor, Deepen, Elicit, a rating question, `gen_options("1,2,3,4,5")`, and a `QUANTIFY_Vn` state with `Vn_self` and `Vn_narrative`.
4. Add every new `Tag` value to the "Allowed values" line.
5. Run the tests. They fail if a variable misses a step, a tag is used but not declared, or a declared tag is never used.

```bash
pip install pytest
pytest -q
```

The tests check structure only. They do not show that the model follows the prompt. Run a few test chats and read them before a deployment.

## What is left out on purpose

Cloud logging, a database, deployment scripts, any closing survey or redirect, and per-case analysis. The deployments in the article used Firestore and Cloud Run. This example keeps only the parts needed to see and test the method.

## Limits

- Tested against the ADK version in `requirements.txt` only.
- The prompt was written for Bahasa Indonesia deployments and is shown here in English. Wording and tone need local review in any other language.
- No other researcher had set up ADEQ at the time of writing, so ease of adaptation is untested.

## Licence

MIT, see [`LICENSE`](LICENSE).
