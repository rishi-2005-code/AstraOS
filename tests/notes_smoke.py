"""Browser regressions for virtual files. Run through desktop_smoke.py."""
from playwright.sync_api import expect


def check_notes(browser, url):
    context = browser.new_context()
    page = context.new_page()
    page.set_default_timeout(4000)
    dialogs = []

    def handle(dialog):
        dialogs.append(dialog.message)
        if dialog.type == "prompt":
            dialog.accept("Saved.txt")
        elif dialog.type == "confirm":
            dialog.dismiss()
        else:
            dialog.accept()

    page.on("dialog", handle)
    page.goto(url)
    page.locator('#tasks [data-app="notes"]').click()
    notes = page.locator('.window[data-app="notes"]')
    editor = page.get_by_label("Text editor")
    editor.fill("Keep this draft")
    page.evaluate("""() => {
        window.oldWrite = Storage.prototype.setItem;
        Storage.prototype.setItem = () => { throw new DOMException('quota exceeded'); };
    }""")
    notes.get_by_text("Save as", exact=True).click()
    assert "Could not save changes" in dialogs[-1]
    expect(notes.locator("strong")).to_contain_text("Untitled.txt")
    expect(editor).to_have_value("Keep this draft")
    page.locator('#tasks [data-app="files"]').click()
    files = page.locator(".filegrid")
    expect(files.get_by_text("Saved.txt", exact=False)).to_have_count(0)
    page.evaluate("() => { Storage.prototype.setItem = window.oldWrite }")
    page.locator('#tasks [data-app="notes"]').click()
    notes.get_by_text("Save as", exact=True).click()
    expect(notes.locator("strong")).to_contain_text("Saved.txt")
    expect(files.get_by_text("Saved.txt", exact=False)).to_have_count(1)
    editor.fill("Different draft")
    notes.get_by_text("Save as", exact=True).click()
    assert "Replace Saved.txt" in dialogs[-1]
    assert page.evaluate("JSON.parse(localStorage['astra.files']).Documents['Saved.txt']") == "Keep this draft"
    expect(notes.locator("strong")).to_contain_text("• Saved.txt")
    notes.get_by_role("button", name="Close", exact=True).click()
    assert "Discard unsaved changes" in dialogs[-1]
    expect(editor).to_have_value("Different draft")
    page.locator('#tasks [data-app="files"]').click()
    files.get_by_text("Welcome.txt", exact=False).click()
    expect(editor).to_have_value("Different draft")
    editor.press("Control+s")
    expect(notes.locator("strong")).to_have_text("Saved.txt — Notepad")
    assert page.evaluate("JSON.parse(localStorage['astra.files']).Documents['Saved.txt']") == "Different draft"
    other = page.context.new_page()
    other.goto(url)
    other.evaluate("""() => {
        const store = JSON.parse(localStorage['astra.files']);
        store.Documents['Other.txt'] = 'Other tab';
        localStorage['astra.files'] = JSON.stringify(store);
    }""")
    expect(files.get_by_text("Other.txt", exact=False)).to_have_count(1)
    editor.fill("Local edits")
    editor.press("Meta+s")
    assert other.evaluate("JSON.parse(localStorage['astra.files']).Documents['Other.txt']") == "Other tab"
    other.evaluate("""() => {
        const store = JSON.parse(localStorage['astra.files']);
        store.Documents['Saved.txt'] = 'Remote edits';
        localStorage['astra.files'] = JSON.stringify(store);
    }""")
    editor.fill("Unsaved revision")
    editor.press("Control+s")
    assert "changed or was removed" in dialogs[-1]
    expect(editor).to_have_value("Unsaved revision")
    assert other.evaluate("JSON.parse(localStorage['astra.files']).Documents['Saved.txt']") == "Remote edits"
    other.close()
    editor.fill("C++ tools, Python and c++ notes")
    editor.press("Control+f")
    query = notes.get_by_label("Find in note")
    query.fill("c++")
    expect(notes.get_by_role("status")).to_have_text("1 of 2")
    query.press("Shift+Enter")
    expect(notes.get_by_role("status")).to_have_text("2 of 2")
    assert editor.evaluate("t => t.value.slice(t.selectionStart,t.selectionEnd)") == "c++"
    query.press("Enter")
    expect(notes.get_by_role("status")).to_have_text("1 of 2")
    query.fill("nonexistent")
    expect(notes.get_by_role("status")).to_have_text("No matches")
    query.fill("Python")
    query.press("Escape")
    expect(query).to_be_hidden()
    expect(editor).to_be_focused()
    notes.get_by_text("✦ Ask Astra", exact=True).click()
    expect(page.locator(".ai-attached")).to_contain_text("6 characters")
    context.close()
