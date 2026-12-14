#!/bin/bash
# The static test suite in chunks of 20 files, each chunk in its own process, with a one-line summary per chunk and a final FINISHED line.
#
#     tools/run_static_tests.sh > /tmp/static.log 2>&1          (run it in the background: about 10 minutes)
#
# Why: the checkers of several tasks load heavy chains of other checkers (1.8 GB each); one pytest process over the whole suite, or its collection, has been killed for memory
# in a shared-memory-limit session. A chunk's summary shows passed / failed / skipped; the two tests that depend on the owner's private cache (`test_player_panel.py::
# test_the_supplied_save_gives_the_records_and_the_survey_of_the_record` and `test_player_skills_view.py::test_the_survey_of_the_saves_is_the_record`) fail in a container
# whose cache differs from the one they expect, and are green in CI. Run one heavy job at a time.
cd "$(dirname "$0")/.." || exit 1
tmp=$(mktemp -d)
ls tests/static/test_*.py | split -l 20 - "$tmp/chunk_"
for c in "$tmp"/chunk_*; do
  out=$(python3 -B -m pytest -q -p no:cacheprovider $(cat "$c") 2>&1 | tail -4 | tr '\n' ' ')
  echo "$out"
done
rm -rf "$tmp"
echo FINISHED
