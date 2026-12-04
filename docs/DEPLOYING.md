# Deploying ADEQ with this bundle

This is the walkthrough for a researcher who wants to run ADEQ in a new organisation. It says what the bundle gives you, what you must supply, and where it stops. It describes design intent. No researcher other than the author has used the bundle yet, so how easy it is for someone else is untested.

## 1. What you get

| Part | What it does |
|---|---|
| `example_org/agent.py` | One agent: the conversation design (`INSTRUCTION`), the button tool `gen_options`, and a callback that strips the hidden `<state>` tag and appends it to a local file. |
| `adeq_state.py` | Parses the tag and writes the log line. No ADK import. |
| `main.py` | Serves the agent over the ADK HTTP API with the ADK developer UI. |
| `tests/` | Structure checks on the prompt and the callback, and one test that pins the event a front end must read. No API key needed. |
| `.agents/skills/adeq-design-survey/SKILL.md` | A skill for an AI coding assistant that turns a brief into a prompt in four confirmed phases. |

## 2. What you must supply

1. **Variables, persona, anchors, scale poles.** These are your research decisions. The assistant drafts, you decide.
2. **A model and an API key.** The example reads `ADEQ_MODEL` (default `gemini-2.5-flash`). The field deployments did not all use one model (see section 8).
3. **A front end** that draws the rating buttons, if you want buttons (section 4).
4. **A log store and a plan for the data**, if you want more than a local file (section 5).
5. **Ethics approval and an anonymity design** for your own setting. The approval of another study does not transfer.

## 3. The steps

1. Set up the repo and run `pytest -q`. It must pass before you change anything.
2. Open the repo in an AI coding assistant that reads `.agents/skills/` (the skill is platform-agnostic and the text can be pasted into another assistant as instructions). Say: *use the adeq-design-survey skill with this brief*, and give it your brief or notes.
3. Work through the phases. The skill asks you to confirm the summary of the brief, then the variable table, before it writes any prompt. It edits a copy of `example_org/`, never the original.
4. Run the tests on your copy: `ADEQ_AGENT_DIR=my_org pytest -q`.
5. Run at least three test chats with the real model and read them (see the skill, Phase 4). The tests do not show that a model follows the prompt.
6. Serve it (`uvicorn main:app`) and put a front end in front of it.
7. Run a pilot with a few colleagues before you invite participants. Read the log lines against the transcripts.
8. Write down the model string, the `google-adk` version, the date and the prompt commit in your deployment notes.

The prompt is the method. The code is plumbing. If you change the order of steps, the one-question rule or where the rating is stored, you are no longer running the method described in the article.

## 4. The front end (not included)

The agent returns data. It does not draw anything. Something else must turn a tool result into buttons, and send the tap back as a message.

When the model calls `gen_options("1,2,3,4,5")`, the ADK `/run` endpoint returns an array of events. The second event holds the tool result (checked with `google-adk` 1.18.0 and pinned by `tests/test_frontend_contract.py`):

```json
[
  {"role": "model", "parts": [
    {"text": "How aligned is your work with that idea of success?"},
    {"functionCall": {"name": "gen_options", "args": {"values": "1,2,3,4,5"}}}]},
  {"role": "user", "parts": [
    {"functionResponse": {"name": "gen_options", "response": {"result": "[\"1\", \"2\", \"3\", \"4\", \"5\"]"}}}]},
  {"role": "model", "parts": [{"text": ""}]}
]
```

A front end must:

1. Create a session, then post each participant message to `/run`. The ADK developer UI does this for you. We found no button code for `gen_options` in its bundled files and did not test how it shows the result, so plan to type the number there.
2. Show the `text` parts in order.
3. When a part has `functionResponse.name == "gen_options"`, parse `response.result` as a JSON array and draw one button per item.
4. When a button is tapped, post its label as a normal user message, and disable the buttons.
5. Never show `<state>` text. The callback already removes it from the model reply before it reaches the event.

A minimal front end is a page with a message list, a text box and a function that does steps 2 to 4. We did not build or test one for this bundle. The field deployments used a separate single-page application that is not part of this bundle and is not released.

**Without buttons.** If you cannot build a front end, the participant can type the number. The ADK developer UI is enough for this. Then the rating is typed, may arrive as words, and the prompt must ask for a number from 1 to 5. The skill flags this. Reply times for typed and tapped ratings are not comparable.

**If your front end differs.** Other chat clients, a messaging app or a survey tool will need their own adapter. The only contract is the `gen_options` tool result above. If a later ADK version changes the event shape, `tests/test_frontend_contract.py` fails. Review this section then.

## 5. Logging (local file only)

`example_org` appends one JSON line per tagged turn to `logs/sessions.jsonl`: `session_id`, `timestamp`, `user_input`, `llm_response`, and the state fields.

What this gives you: each stored rating sits on the same line as the narrative turn that follows it, and a session that stops early still keeps the ratings already given.

What it does not give you:

- **No lines for untagged turns.** A turn with no `<state>` tag is not logged. Compare the file with the transcripts in the pilot. Ask the model for a tag on every reply, as the example does, and check that it does.
- **No latency measure.** `timestamp` is the time the line was written, after the model replied. The gap between two lines includes the model's generation time, the network and the participant's time. The field analysis in the article used the same kind of gap, so reply times there include model time and idle time. Button taps and typed answers are not comparable on one scale, and the log does not record which was which.
- **No input type, no model latency field.** Add them in your callback if reply time matters to your study.
- **No concurrency or retention.** A local append-only file is fine for a pilot. A real deployment needs a database, access control, a retention rule and a way to delete a session on request.
- **No guard against loops or runaway sessions.** One retained field session had a message holding only a digit, repeated 326 times. Add a turn cap and a repeat check if you expect real traffic.
- **No participant data in this repo.** `logs/` is git-ignored. Keep it that way. Real participant text must not be published.

The field deployments wrote to Firestore from the callback and recorded a session turn counter. That code is not in this bundle, because it is tied to one cloud project.

## 6. Orchestration is ADK only

The bundle is for one agent in the Google Agent Development Kit. It does not show:

- how to run ADEQ in another framework (LangGraph, OpenAI Agents SDK, a raw API loop). The prompt text should carry over. The callback, the tool and the tests will not.
- multi-agent set-ups with a main agent and sub-agents. The field deployments were single agents.
- a deployed service. `main.py` serves locally. Cloud hosting, scaling, authentication and rate limits are yours to build. The field deployments ran on a managed container service.
- a code-level stop after buttons. The prompt tells the model to stop after `gen_options`. Two field agents also append a `<WAIT>` marker to the model reply and cut everything after it in the callback. The example does not.
- a guard for a model that writes the state as a function call, which one field agent handles by dropping that turn.

The ADK version is pinned (`google-adk==1.18.0`). The tests pass on that version and on 2.14.0, and the callback reads a private ADK attribute (`_invocation_context`), which may change.

## 7. Language

The field prompts were written in Bahasa Indonesia. The example is in English and was not tested with participants. Wording, tone, dialect and the meaning of a 1 to 5 scale all need local review, and a pilot read by someone who speaks the participants' language.

## 8. Other limits of the bundle

1. **The model is not constant.** Two field ADEQ cases ran `gemini-3.5-flash-lite` and three ran `gemini-2.5-flash`, so differences between cases can come from the model. The example defaults to `gemini-2.5-flash`, which is not the model of the most recent cases. Report your model string.
2. **Structure tests, not behaviour tests.** The tests read the prompt text and a stand-in callback. They do not check that a model asks one question per turn, stops after buttons, or stores the right number. In the field logs, the checks that could be made (article, Table 4) found stored ratings that equalled no pressed number in every case, though a miss is not always an error.
3. **One researcher, one language, one country.** Nobody else has set ADEQ up. The skill is untested by anyone but its author.
4. **The skill is a draft.** It was audited against the field prompts and logs. Its rules were checked by adapting the example to a new variable set and running the tests (no model call). It has not been used on a real new organisation.
5. **The prompt is not the field prompt.** The example is a three-variable English teaching version. The field prompts are longer, in Bahasa Indonesia, and name real organisations, so they are not released. The article's Supplementary File S1 holds masked excerpts.
6. **Ratings have no external criterion.** The bundle stores what the participant pressed. It cannot tell you the number is valid.
7. **No analysis code.** Funnel, bounce, straight-lining and fidelity checks from the article are not included. They depend on the study's log format and a private database.
8. **Anonymity is a promise in the prompt, not a property of the system.** The log holds free text that may name people. Whether the setting is anonymous depends on how participants reach the chat and what your logs and hosting record. Design that yourself.
9. **Ethics and consent are not handled.** There is no consent screen, no withdrawal route and no data-protection setup in the code.
