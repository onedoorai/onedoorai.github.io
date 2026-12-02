---
title: "The retirement re-test"
description: "Testing a retiring model's replacement on its suites and on each affected team's own suite."
---

# The retirement re-test

Since 1.1.3, off unless a catalogue model says `replaced_by:` (with the evals block and `eval_gate`). For a model within
its review window, the onboarding repository's `model-watch.yml`:

1. Opens the model's issue (as before).
2. Opens a bot PR that makes the replacement testable, checked against the settings rules first: an eval team alias on
   it (`r-<model>`), and, when no team uses the replacement and it has no status and no suites, `status: candidate` with
   the retiring model's suites. A replacement in use is never made a candidate.
3. After that is merged and deployed, runs the gate on the replacement's suites and on each affected team's own suite on
   the replacement (`<team>/<alias>:<replacement>`); every outcome is committed through the gate's bot PR.
4. Comments on the issue with each subject's status, the cost per 1,000 samples for the replacement (from the run) and
   the retiring model (from its last passed evidence, or the same calls at its catalogue price, marked as an estimate),
   and the evidence links. The comment's marker stops a second run for the same configuration.

Moving each team stays a reviewed PR. A team suite's summary on the replacement approves the move only if the
configuration after the move is the same one. The steps by hand: `onedoorai retest plan|propose|report --settings
settings`.
