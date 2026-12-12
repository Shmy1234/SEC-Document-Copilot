# SEC Document Copilot on mobile

**Decision: responsive web only.** The public replay works from a shareable browser URL with four recorded scenarios. The task on a phone is to read a turn and inspect the exact source. The responsive replay already supplies that workflow and keeps the recorded mode visible. Republishing it in a native wrapper would add an install step and lifecycle work for the same reading task.

| Layout | Reading and inspection |
| --- | --- |
| Compact, below 768 px | Case choices above one conversation pane. A citation opens a full-height evidence sheet. Back and Escape restore focus to the opening citation. Controls wrap for larger text and narrow viewports. |
| Medium, 768–1279 px | The conversation and evidence stay in reading order. At 1024 px, the scenario list gets its own column. The selected citation persists when resizing between sheet and inline views. |
| Expanded, from 1280 px | Scenario library, answer and evidence appear side by side. Each pane keeps its role and keyboard access. |

Replay supports a ready question, playing, paused, recorded result, recorded refusal and withheld result. The public recordings are fetched with the web assets. An already loaded replay remains usable if the connection drops, but the web app has no offline cache for cold entry or offline live questions. Share a scenario using its URL. The replay has no file import or export.

A future native companion would need an independently useful mobile workflow, such as a verified filing-passage reading list. An authenticated implementation would need supported mobile sign-in redirects, device-backed session storage and sign-out cleanup, tenant-scoped reading-list and evidence endpoints, and an explicit offline cache policy with revocation and stale-data handling. Its live question flow would need tested cancellation, reconnection and retry after suspension, with grounding failures and incomplete turns kept distinct. It would use short-lived user sessions and server-side secrets. A full native app would also have to verify the research workflow, background recovery, and VoiceOver and TalkBack behavior on both platforms.

The decision follows platform guidance on adaptive list-detail layouts, text scaling, reachable back controls, accessibility names and reduced motion. [Apple layout](https://developer.apple.com/design/human-interface-guidelines/layout) · [Apple accessibility](https://developer.apple.com/design/human-interface-guidelines/accessibility) · [Android canonical layouts](https://developer.android.com/develop/ui/compose/layouts/adaptive/canonical-layouts) · [React Native accessibility](https://reactnative.dev/docs/accessibility)
