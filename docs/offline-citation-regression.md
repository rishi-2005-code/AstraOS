# Offline citation regression

Run the local server without an LLM and import a fictional text file with two paragraphs containing different, unique terms.

1. Query the first term and verify the cited excerpt matches the first paragraph exactly.
2. Query a term absent from the file; verify no unsupported source is presented.
3. Import a second file with the same filename but different content; check source identity and excerpts.
4. Delete the first file from the library, if supported; check whether it is still returned and document the behavior.
5. Restart the server and repeat the query; record whether persistence matches the documented storage policy.

Use a temporary profile and fictional files. Record commit, browser, actual source IDs and observed excerpts. Do not treat a citation link alone as evidence of answer correctness.
