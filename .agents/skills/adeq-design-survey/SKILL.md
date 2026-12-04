---
name: adeq-design-survey
description: Use when the user wants to design a new ADEQ survey agent from a meeting brief or notes. Reads the brief, proposes variables, confirms them with the user, then turns a copy of example_org/agent.py into the full instruction prompt and checks it with the tests.
---

# Design an ADEQ agent: brief, variables, prompt, check

ADEQ (Anchor, Deepen, Elicit, Quantify) is a prompt structure. For each variable the agent elicits a narrative, then the participant gives a 1 to 5 rating of their own. This skill turns a brief into that prompt by editing a copy of `example_org/agent.py`.

Work in three confirmed phases and a check. Do not start the next phase until the user approves the current one. The user decides the variables, persona, anchors and scale labels. You draft, they decide. Ask the user a question and wait for the answer; do not guess.

Read [`docs/DEPLOYING.md`](../../../docs/DEPLOYING.md) once at the start. It says what this bundle does and does not cover (front end for buttons, logging store, orchestration).

---

## Step 0: set up

1. Run `pytest -q` from the repo root. If it fails, stop and tell the user. Do not edit anything on top of a failing baseline.
2. Read `example_org/agent.py` in full. It is the template. Its `INSTRUCTION` is the reference for section order and wording style.
3. Copy `example_org/` (including `__init__.py`) to a new folder named for the deployment, for example `my_org/`. Set `AGENT_NAME` in the copy. Never edit `example_org/`.

## Phase 1: read the brief

The user gives a brief file or pastes notes. Read all of it. Present a summary and let the user correct it before you propose anything:

- **Participants:** who they are (role, seniority, channel, daily reality) and the language or dialect to write in.
- **Context:** organisation, what the findings feed into, what the client wants to understand.
- **Constraints:** anonymity promise, tone, session length the client expects.
- **Approval:** whether ethics approval covers this deployment, and who holds the data. Ask if the brief does not say. The approval of another study does not transfer.
- **Front end:** how participants will reach the chat and whether rating buttons will be drawn (see `docs/DEPLOYING.md`, section 4). If not, the participant types the number.
- **Open items:** anything unresolved that changes the design.

Ask: "Does this summary capture the brief? Anything to add or correct before I propose variables?" Wait.

## Phase 2: propose variables

Present one table row per variable:

| Field | Content |
|---|---|
| **Code** | `V1`, `V2`, ... in the order asked. `V0` is optional context. |
| **Theme** | What it measures, in one line. |
| **Anchor type** | A recalled event, an inner moment (a feeling or thought that arose), or a self-started action. Say which. Not every anchor is a real incident. |
| **Anchor goal** | The one specific moment to bring to mind. Never an opinion. |
| **Deepen goal** | What concrete detail to find out: who, what was done or said, what followed. |
| **Elicit goal** | What the moment meant to the person, or what they would change. |
| **Rating question and poles** | The question, what 1 means, what 5 means, and whether a high number is good or bad. |
| **State keys** | `Vn_self` (the number) and `Vn_narrative` (one sentence). |

Rules:

- Every variable yields a narrative and the **participant's own** rating. The rating is the number the participant pressed or typed. Never infer it from the narrative, and add no model-generated score field. No ground truth exists for the number.
- Write the poles in full for every variable. For a barrier variable (a high number is bad), say so in the table and tell the user: its results must not be reported as good news, and identical ratings across variables mean different things.
- The field prompts had 3 to 5 variables. More variables mean a longer session, and sessions that stop part-way keep only the ratings already given. Tell the user the expected length and write a realistic duration into the opening. Do not promise a short session you have not timed.
- Context questions (`V0`) are optional, few, and never forced. If the participant declines, record "Prefer not to say" and go on.
- ADEQ ends at the last rating. Do not add a summary-confirmation step or a closing redirect unless the user asks for one. Both are outside the method, and many sessions never reach a last step.

Also propose the persona (name, tone, relationship to the participant), the anonymity wording (name what is not shared), and the full list of allowed `Tag` values. Ask: "Does this variable set cover what you need? Any to add, remove or rename?" Wait.

## Phase 3: write the prompt

Edit `INSTRUCTION` in the copy. Keep the section order of `example_org/agent.py`, because the tests read it:

1. Identity and research aim. The aim is never stated to the participant. Anonymity wording.
2. Tone and turn rules: warm, one turn one question, hard stop after buttons, no copied wording, no judging.
3. Guardrails: no variable names in visible text, one variable at a time, no pressure on identity, buttons only where the flow says so, one rating per variable.
4. Hidden state tag: every reply ends with flat JSON in `<state>`. List the allowed `Tag` values on one line starting `Allowed values for`.
5. Turn patterns, then the four steps.
6. Conversation flow under `#### PHASE 1`, `#### PHASE 2`, `#### PHASE 3`. In Phase 2, one `**LOOP Vn: ...**` block per variable with `PROBE_Vn, Anchor`, `PROBE_Vn, Deepen`, `PROBE_Vn, Elicit`, `ASK_QUANTIFY_Vn` (with `gen_options("1,2,3,4,5")`) and `QUANTIFY_Vn:` (with the state example).
7. Base knowledge.

Write these in the participants' language where the brief says so. Keep the structural labels the tests look for.

**Writing rules.** Each comes from a failure seen in the field or from the method.

- **The flow says what to find out, not what to say.** No question marks in the flow, no quoted wording. In the field, 81% and 82% of the agent replies that followed a rating press opened with the same word and the digit ("Angka 3 ..."), the pattern used in the sample dialogue of those two prompts. Three field prompts without a sample dialogue did so in 0% to 26%. Those two deployments also ran a different model than the other three, so the model and the sample dialogue cannot be told apart. The example forbids a sample dialogue as a precaution, and a test checks it. Treat it as a design choice, not a tested effect.
- **Say the stop points in words.** After `gen_options`, the model must write nothing. Two field agents add a `<WAIT>` marker to the prompt and cut everything after it in the callback, as a code-level stop on top of the prompt rule. A third has the marker in its prompt but no cut in its callback. The example uses the prompt rule only (see `docs/DEPLOYING.md`, section 6).
- **Store each rating at its own step.** Put the state with `Vn_self` on the first reply after the participant gives the number, and nowhere later. Sessions often stop before the end, so a closing summary state is not a safety net. In two field cases a final-state tag was logged in only 27% and 23% of the sessions that had a rating tag.
- **State is flat.** Give one flat example per variable. A nested object makes the value unqueryable.
- **One question per turn.** A question followed by its options is one question. A turn with two questions breaks the rule even when the second is a courtesy.
- **Rating in words.** If the participant answers the rating question in words, the agent should ask once for a number from 1 to 5 and never infer one. This is not in `example_org` and is untested. Add it only if the user agrees, and report it as a change.
- **Base knowledge is facts and vocabulary.** Company terms, program names, scale of the organisation. Do not write the answers you expect to hear.
- **Probe patterns from field practice (untested, wording is yours to write):** if the participant says the moment never happened on a barrier variable, probe once more before accepting; recap the story in one clause before asking the rating question, never ask it cold; after the number, acknowledge it in one sentence without judging, then move on.

Do not copy a prompt, persona name, company name or participant wording from another deployment into the new agent or the repo.

## Phase 4: check

1. Run `ADEQ_AGENT_DIR=my_org pytest -q`. The tests check structure only: every variable has the four steps and a rating step with buttons and both state keys; every tag used is declared and every declared tag is used; the flow has no question marks; there is no sample dialogue; the rules against variable names and copied wording are present. A pass does not show that a model follows the prompt.
2. Run at least three test chats with the real model, with different answers, and read the transcripts. Look for: a sentence repeated across turns or chats; two questions in a turn; any text after a button call; a variable name in visible text; a rating stored on the wrong turn or different from the number given; the same digit sent over and over.
3. Check the log. `example_org` writes a line only for a turn that carries a state tag. A turn the model forgot to tag leaves no line, so compare the log with the chat transcript in the first test chats.
4. Record, in the deployment notes: the model string, the `google-adk` version, the date, and the prompt file's commit. The model is part of the method, and the field cases did not all run the same model.
5. Hand the user the list of what this bundle does not do (`docs/DEPLOYING.md`, section 8) before they plan the field work.

## Known issues from the field

- **Ratings kept only in a closing state are lost on dropout.** In two field cases only about a quarter of the sessions with a rating tag reached a closing-state tag, so each rating needs its own tagged turn.
- **Output loops.** One retained field session had an agent message holding only a digit, repeated 326 times. The example has no guard. One field agent caps a session at 80 turns, and its own code comment says that number is not validated. That cap is not in this bundle.
- **State as a tool call.** A code comment in one field agent says one model version sometimes emitted the state as a function call, which raised "Tool not found", and its callback drops that turn. We did not count how often. The example does not guard against it.
- **Reply time includes model time.** The delay between two logged turns covers the participant's thinking and typing plus the model's generation time. Button taps and typed answers are not comparable on one scale.
