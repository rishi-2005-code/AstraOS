# Offline citation regression

Use a temporary library with no model running. Import only
[the fictional source](fixtures/citation-source-alpha.txt). The numbers are
invented. Keep these instructions out of the index so the missing identifier
stays absent.

1. Extract an answer for `juniper-alpha-42`, then for `cedar-beta-07`.
   Each answer should quote the matching sentence with its source label.
   Both sentences fit in one indexed chunk, so the source viewer can show both.
2. Search for `willow-gamma-99`. An empty library match is expected.
3. Replace the file under the same name with the text “Replacement orchid.”
   Confirm that `orchid` finds the replacement and `Juniper` no longer matches.
4. Restart with the same storage directory. Check that only the replacement persists.
5. Delete the document and restart. Neither term should return the deleted source.

Record the commit, browser, excerpts and document names. Labels such as
`S1` describe rank within a response and may be reused in later responses.

Run the equivalent library checks from the repository root with
`python3 -m unittest discover -s tests -p test_offline_citations.py -v`.
