# PyQt5-Revision-App
Desktop PyQt5 mathematics revision app powered by Gemini (gemini-3.5-flash-lite) with background QThread topic/content loading, syllabus-aware prompts, and spoiler-guarded practice questions.

A desktop PyQt5 application for generating syllabus-aligned mathematics revision notes, formulas, common mistakes, and practice questions using the Google GenAI SDK (`gemini-3.5-flash-lite`).

## Features
- **Dynamic Syllabus Topics:** Fetches topic lists asynchronously via `TopicLoadThread` for `Cambridge As Math`, `Cambridge A2 Math`, and `AKU-EB Math` (excluding exam paper titles/numbers).
- **Study Modes:** Supports `Revision Notes`, `Formula`, `Common Mistakes`, and `Practice Questions`.
- **Difficulty Gating:** Enables `difficulty_combobox` (`Beginner`, `Intermediate`, `Advanced`) only when `Practice Questions` is selected.
- **Spoiler-Guarded Answers:** Splits responses on `===ANSWERS===` so questions render first in `content_broswer` while solutions stay hidden until `reveal_ans_Button` is clicked.
- **Stale-Response Protection:** Uses request counters (`request_counter` and `content_counter`) so rapid syllabus changes or refreshes cannot overwrite newer UI state.
- **Refresh & Header Sync:** Updates `header_label` via `format_study_header()` and supports re-fetching the current selection with `refresh_Button`.

