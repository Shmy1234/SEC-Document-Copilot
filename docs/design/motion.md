# Replay choreography

The signature interaction connects a recorded claim to its exact filing excerpt. It starts when the reader plays a saved turn or steps straight to its result. The reader chooses when to open its citation, so an automatic transition never opens a modal or moves focus while someone is reading.

| Beat | Trigger and timing | Static frame | Source |
| --- | --- | --- | --- |
| Context | Open a scenario. Play waits up to 900 ms before revealing the whole result. Pause holds this frame and its remaining delay. Step advances immediately, and Reset restores the question. | Question, filing scope, replay controls, and explicit simulated timing while playing | Recorded evaluation question. The playback delay is simulated |
| Result | Play finishes, or Step is activated. The entire outcome appears at once and playback controls retain focus. | Recorded answer and its citations, recorded refusal, or grounding-failure notice | Recorded result. Scenario labels and explanatory notices are editorial |
| Evidence | Open a citation. Pointer and touch activation settle the excerpt from 6 px below its position over 200 ms with an ease-out curve. The title, exact highlighted text and chunk ID are available at entry. Closing is immediate. | Filing label, location, exact excerpt and chunk ID in the inspector or full-height sheet | Recorded excerpt and metadata. Motion is a conceptual indication of the answer-to-passage relationship |

All cases are seeded from [evaluation run 1](../../backend/evals/results/answer_runs/run1.json) by [the fixture script](../../scripts/seed-demo.mjs). Playback never exposes model tokens or stages. Missing evidence has no citation target, and a grounding failure has no answer text.

Keyboard citation activation and citation stepping use the static frame. The evidence heading receives focus, and Escape or Back returns focus to the opening citation. Reduced motion skips the simulated delay and quote transition. Backgrounding or scrolling the controls out of view pauses playback, which resumes only on request. The quote transition starts only in view and cancels when hidden, closed, or replaced. A single timeout and the browser's animation API handle timing and movement without any frame-by-frame React state.

A timed modal, staged model reasoning and animated benchmark figures were rejected. The saved turn supplies a question, an outcome and, where available, a passage. The single movement is reserved for their visible connection.
