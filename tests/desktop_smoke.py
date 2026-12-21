"""Optional Playwright check. Uses a temporary database and a local protocol fixture."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from test_local_api import desktop
from notes_smoke import check_notes


def check(page, url, calls):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("dialog", lambda dialog: dialog.accept(dialog.default_value))
    page.set_default_timeout(5000)
    page.goto(url)
    work = page.locator(".ai-work")
    question = work.get_by_label("Question", exact=True)
    status = work.get_by_role("status")
    nav = work.locator(".ai-nav")
    mode = work.get_by_label("Assistant mode")
    expect(question).to_be_enabled()
    page.locator('#tasks [data-app="notes"]').click()
    editor = page.get_by_label("Text editor")
    editor.fill("Torque is 5 Nm. Hidden remainder.")
    editor.evaluate("field => field.setSelectionRange(0,15)")
    page.get_by_text("✦ Ask Astra", exact=True).click()
    work.get_by_text("Key passages", exact=True).click()
    question.press("Enter")
    expect(work.locator(".ai-message")).to_contain_text("5 Nm")
    expect(work.locator(".ai-message")).not_to_contain_text("Hidden remainder")
    assert not calls
    work.get_by_label("Save answer to Documents").click()
    expect(status).to_contain_text("Saved Documents/")
    with page.expect_download() as download:
        work.get_by_label("Export Markdown").click()
    assert "Torque is 5 Nm." in Path(download.value.path()).read_text(encoding="utf-8")
    nav.get_by_text("Library").click()
    expect(work.get_by_text("Indexed files · 0")).to_be_visible()
    expect(work.get_by_text("Documents/Astra answer.md")).to_be_visible()
    work.locator('input[type=file]').set_input_files({
        "name": "paper.txt", "mimeType": "text/plain", "buffer": b"Solar panels on the west roof."})
    expect(status).to_contain_text("Indexed paper.txt")
    work.get_by_role("button", name="Overview", exact=True).click()
    question.press("Enter")
    expect(work.locator(".ai-message").last).to_contain_text("west roof")
    assert not calls
    nav.get_by_text("Models").click()
    work.get_by_label("Model provider").select_option("openai")
    work.get_by_label("Chat model").select_option("coder")
    work.get_by_text("Use model").click()
    nav.get_by_text("Library").click()
    file_filter = work.get_by_label("Filter files and notes by name")
    file_filter.fill("PAPER")
    expect(work.get_by_text("Indexed files · 1")).to_be_visible()
    expect(work.get_by_text("Documents/Astra answer.md")).to_be_hidden()
    file_filter.fill("answer.md")
    expect(work.get_by_text("Documents/Astra answer.md")).to_be_visible()
    expect(work.get_by_label("Reindex paper.txt")).to_be_hidden()
    file_filter.fill("unknown.pdf")
    expect(work.get_by_text("No matching files or notes.")).to_be_visible()
    file_filter.press("Escape")
    work.get_by_label("Reindex paper.txt").click()
    expect(status).to_contain_text("Reindexed paper.txt")
    work.get_by_text("Ask", exact=True).click()
    question.fill("solar")
    question.press("Enter")
    expect(work.locator(".ai-message").last).to_contain_text("Fixture answer")
    assert [data["model"] for _, data in calls] == ["vec", "vec", "coder"]
    nav.get_by_text("New conversation").click()
    mode.select_option("chat")
    for i in range(6):
        question.fill("Turn " + str(i))
        question.press("Enter")
        expect(work.locator(".ai-message")).to_have_count(i + 1)
    messages = calls[-1][1]["messages"]
    assert len(messages) == 10 and messages[1]["content"] == "Turn 1"
    assert "west roof" not in str(messages)
    nav.get_by_text("Command Center").click()
    panel = page.locator('.window[data-app=command]')
    panel.locator("textarea").fill("Review my draft")
    panel.get_by_text("Open draft in Assistant").click()
    expect(question).to_have_value("Review my draft")
    assert len(calls) == 9
    page.reload()
    expect(question).to_be_enabled()
    expect(work.locator(".ai-model")).to_have_text("coder")
    expect(work.locator(".ai-message")).to_have_count(0)
    page.locator('#tasks [data-app="assistant"]').click()
    page.keyboard.press("Control+k")
    expect(question).to_be_focused()
    page.locator("#startbtn").click()
    page.locator("#search").fill("Check my notes")
    page.locator("#search").press("Enter")
    expect(question).to_have_value("Check my notes")
    assert len(calls) == 9
    mode.select_option("rag")
    question.fill("solar uncited test")
    question.press("Enter")
    expect(work.locator(".ai-message")).to_contain_text("Showing direct excerpts")
    expect(work.locator(".ai-message > .ai-text")).to_contain_text("west roof")
    draft = work.get_by_text("Unverified model response", exact=True)
    expect(draft).to_be_hidden()
    work.get_by_text("Review uncited model draft").click()
    expect(draft).to_be_visible()
    page.set_viewport_size({"width": 390, "height": 844})
    work.get_by_label("Show navigation").click()
    nav.get_by_text("Library").click()
    expect(work.get_by_text("Documents/Astra answer.md")).to_be_visible()
    work.get_by_label("Remove paper.txt").click()
    expect(status).to_contain_text("Removed")
    assert work.evaluate("el => el.scrollWidth === el.clientWidth")
    work.get_by_label("Show navigation").click()
    nav.get_by_text("New conversation").click()
    mode.select_option("chat")
    literal = "~~~~\n![external](https://example.invalid/img)\n<div>draft</div>"
    question.fill(literal)
    question.press("Enter")
    expect(work.locator(".ai-message")).to_have_count(1)
    with page.expect_download() as exported:
        work.get_by_label("Export Markdown").click()
    markdown = Path(exported.value.path()).read_text(encoding="utf-8")
    assert "~~~~~text\n" + literal + "\n~~~~~" in markdown
    assert "## Answer\n\n~~~text\nChat reply\n~~~" in markdown
    assert not errors, errors


if __name__ == "__main__":
    with desktop() as (url, calls), sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN"))
        try:
            check(browser.new_page(), url, calls)
            check_notes(browser, url)
            print("AstraOS desktop smoke passed")
        finally:
            browser.close()
