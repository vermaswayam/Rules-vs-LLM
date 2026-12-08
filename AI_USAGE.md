# AI usage

I used Codex to help interpret the brief, work with the official sources, write
and test code, investigate failures, and draft documentation. I used Gemini for
the recorded query-time tax, compilation, and data-quality experiments. I worked
without other people; AI assistance is part of the implementation and is not a
substitute for my understanding or review.

The bundled compiled-policy candidates were authored by Codex and checked against
the deterministic fixtures. They use the same tax interpreter as the hand policy;
they are a different authoring path, not an independent calculation engine.
Gemini compilation was measured separately. The recorded run is complete, but
that does not mean every model response was correct.

One AI mistake was an early Section 80D calculation. It assigned INR 4,000 of the
shared INR 5,000 preventive-check-up cap to a family bucket already filled by
premiums, leaving only INR 1,000 for the parents' check-up. That gave a deduction
of INR 26,000 instead of INR 29,000. A regression test exposed the mistake, and
the allocation was changed to use the shared cap only where a bucket has room.
The test is `test_checkup_cap_not_wasted_on_already_full_bucket`.

The frozen oracle and official calculator observations provide checks on the
results, but they do not independently establish every deduction interpretation.
The results reports describe the evidence and its limits.
