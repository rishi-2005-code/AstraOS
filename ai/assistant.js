/* Astra Intelligence. Conversations and selections live only in this window. */
(() => {
  const icon = window.astraIcon;
  function el(tag, cls, text) {
    const element = document.createElement(tag);
    if (cls) element.className = cls;
    if (text != null) element.textContent = text;
    return element;
  }
  function button(text, symbol, click, cls = "") {
    const b = el("button", cls);
    b.type = "button";
    b.title = text;
    b.setAttribute("aria-label", text);
    if (symbol) b.append(icon(symbol, 17));
    if (!cls.includes("icon-only")) b.append(el("span", null, text));
    b.onclick = click;
    return b;
  }
  const count = (n, label) => n + " " + label + (n === 1 ? "" : "s");
  const option = (value, label) => {
    const o = el("option", null, label);
    o.value = value;
    return o;
  };
  const select = (label) => {
    const s = el("select");
    s.setAttribute("aria-label", label);
    return s;
  };
  let saved = {};
  try {
    saved = JSON.parse(sessionStorage.getItem("astra.profile")) || {};
  } catch {}
  const profile = () => ({ ...saved });
  const available =
    location.protocol === "http:" && location.hostname === "127.0.0.1";
  async function api(path, data, signal) {
    if (!available)
      throw Error("Start python3 ai/server.py and open http://127.0.0.1:8765.");
    const r = await fetch("/api/" + path, {
      ...(data === undefined
        ? {}
        : {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data),
          }),
      signal,
      cache: "no-store",
    });
    const value = await r.json();
    if (!r.ok)
      throw Error(
        value.error || "The local service could not finish this request.",
      );
    return value;
  }
  function mount(w, desktopFiles, openApp, initial, saveAnswer) {
    const root = el("div", "ai-work"),
      nav = el("aside", "ai-nav"),
      main = el("div", "ai-main");
    const top = el("div", "ai-top"),
      body = el("div", "ai-body"),
      foot = el("div", "ai-foot");
    const status = el("div", "ai-status"),
      composer = el("div", "ai-composer"),
      field = el("textarea"),
      tools = el("div", "ai-tools"),
      recent = el("div", "ai-recent"),
      scope = select("Source document"),
      mode = select("Assistant mode"),
      hybrid = el("input"),
      title = el("div", "ai-title");
    const choices = [
      ["rag", "Ask files"],
      ["chat", "Chat"],
      ["agent", "Research"],
      ["overview", "Overview"],
      ["extract", "Excerpts"],
      ["search", "Search"],
    ];
    const modelButton = button(
      "Models",
      "models",
      () => view("models"),
      "ai-model",
    );
    const menu = button(
      "Show navigation",
      "menu",
      () => root.classList.toggle("nav-open"),
      "icon-only ai-nav-trigger",
    );
    const send = button(
      "Send",
      "send",
      () => submit(),
      "icon-only primary ai-send",
    );
    const cancel = button(
      "Cancel",
      "stop",
      () => pending?.abort(),
      "icon-only ai-cancel",
    );
    const add = button(
      "Import document",
      "attach",
      () => pick.click(),
      "icon-only",
    );
    const pick = el("input");
    pick.type = "file";
    pick.hidden = true;
    pick.accept = ".txt,.md,.log,.csv,.json,.docx,.pdf,.py,.js,.ts";
    const history = [],
      buttons = {},
      device = el("div", "ai-device");
    let current,
      page = "chat",
      pending = null,
      profiles = [],
      documents = [],
      disposed = false;
    const activeModel = () => profiles.find((p) => p.id === saved.provider);
    function newThread() {
      current = {
        items: [],
        mode: "rag",
        source: "",
        note: null,
        question: "",
        hybrid: false,
      };
      history.unshift(current);
      if (history.length > 10) history.pop();
    }
    const start = () => {
      if (pending) return;
      newThread();
      view("chat");
      if (!matchMedia("(pointer:coarse)").matches) field.focus();
    };
    const newButton = button("New conversation", "plus", start, "primary");
    const navItems = el("div", "ai-links");
    for (const [id, label, symbol] of [
      ["chat", "Assistant", "assistant"],
      ["library", "Library", "library"],
      ["models", "Models", "models"],
    ]) {
      buttons[id] = button(label, symbol, () => view(id));
      navItems.append(buttons[id]);
    }
    navItems.append(
      button("Command Center", "command", () => {
        root.classList.remove("nav-open");
        openApp("command");
      }),
    );
    const erase = button(
      "Clear conversation",
      "trash",
      () => {
        if (
          !pending &&
          confirm("Clear this conversation and its attached note?")
        ) {
          history.splice(history.indexOf(current), 1);
          if (history.length) {
            current = history[0];
            view("chat");
          } else start();
        }
      },
      "icon-only",
    );
    function markdown(item) {
      // Treat pasted HTML, model output and imported Markdown as literal text.
      // Choose a fence longer than any sequence in that block, including code.
      function block(value) {
        let width = 3;
        for (const match of value.matchAll(/~~~+/g))
          width = Math.max(width, match[0].length + 1);
        const fence = "~".repeat(width);
        return fence + "text\n" + value + "\n" + fence;
      }
      const sources = (item.sources || []).map(
        (s) => "### [" + s.id + "] Passage " + s.chunk + "\n\n" +
          block(s.name + "\n\n" + s.text),
      );
      return [
        "## Question",
        block(item.question),
        "## Answer",
        block(item.evidence_preview || item.answer || ""),
        item.evidence_preview &&
          "Only source excerpts were saved. The model draft had no matching citations.",
        item.notice,
        item.retrieval_notice,
        ...sources,
      ]
        .filter(Boolean)
        .join("\n\n");
    }
    const download = button(
      "Export Markdown",
      "down",
      () => {
        const md = current.items.map(markdown).join("\n\n---\n\n");
        const a = el("a");
        a.href = URL.createObjectURL(new Blob([md], { type: "text/markdown" }));
        a.download = "Astra-conversation.md";
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 2000);
      },
      "icon-only",
    );
    nav.append(
      newButton,
      navItems,
      el("div", "ai-eyebrow", "This session"),
      recent,
      device,
    );
    top.append(menu, title, modelButton, download, erase);
    status.setAttribute("role", "status");
    body.setAttribute("aria-live", "polite");
    field.rows = 2;
    field.maxLength = 2000;
    field.setAttribute("aria-label", "Question");
    field.oninput = () => {
      current.question = field.value;
      send.disabled = !field.value.trim() || !!pending;
    };
    field.onkeydown = (e) => {
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        submit();
      }
    };
    mode.onchange = () => {
      current.mode = mode.value;
      compose();
      if (!current.items.length) drawChat();
    };
    scope.onchange = () => {
      current.source = scope.value;
      compose();
      if (!current.items.length) drawChat();
    };
    const hybridLabel = el("label", "ai-hybrid", "Hybrid");
    hybrid.type = "checkbox";
    hybridLabel.prepend(hybrid);
    hybrid.onchange = () => {
      current.hybrid = hybrid.checked;
    };
    const attached = el("div", "ai-attached");
    tools.append(add, mode, scope, hybridLabel, cancel, send);
    composer.append(attached, field, tools);
    foot.append(composer, status);
    main.append(top, body, foot);
    root.append(nav, main, pick);
    w.body.replaceChildren(root);
    const tell = (text, error = false) => {
      status.textContent = text;
      status.classList.toggle("error", error);
    };
    function busy(value) {
      root.classList.toggle("busy", value);
      for (const control of root.querySelectorAll(
        "button,select,input,textarea",
      )) {
        if (control !== cancel && control !== menu) control.disabled = value;
      }
      if (value && page !== "chat") top.append(cancel);
      else tools.insertBefore(cancel, send);
      cancel.hidden = !value;
      send.hidden = value;
      if (!value) compose();
    }
    async function run(message, fn) {
      if (pending || disposed) return;
      const task = new AbortController();
      pending = task;
      busy(true);
      tell(message);
      try {
        await fn(task.signal);
      } catch (error) {
        if (!disposed)
          tell(
            error.name === "AbortError"
              ? "Stopped waiting. The local server may still finish the request."
              : error.message,
            true,
          );
      } finally {
        pending = null;
        if (!disposed) {
          busy(false);
          if (
            page === "chat" &&
            document.activeElement === document.body &&
            !w.el.classList.contains("hidden") &&
            !matchMedia("(pointer:coarse)").matches
          )
            field.focus({ preventScroll: true });
        }
      }
    }
    function modelSummary() {
      const p = activeModel(),
        label = saved.model || p?.chat_model || "Select model";
      modelButton.querySelector("span").textContent = p?.online
        ? label
        : "Offline";
      modelButton.title = p?.online ? label : "Open local model settings";
      modelButton.classList.toggle("online", !!p?.online);
      device.replaceChildren(
        icon("terminal", 17),
        el("div", null, p?.online ? p.label : "Local workspace"),
      );
    }
    function updateNav() {
      Object.keys(buttons).forEach((key) =>
        buttons[key].classList.toggle("selected", key === page),
      );
      recent.replaceChildren();
      for (const h of history) {
        if (!h.items.length) continue;
        const label = h.note?.name || h.source;
        const b = button(
          (label ? label + " · " : "") + h.items[0].question,
          "chat",
          () => {
            current = h;
            view("chat");
          },
        );
        b.classList.toggle("selected", current === h && page === "chat");
        recent.append(b);
      }
      if (!recent.children.length)
        recent.append(
          el(
            "p",
            "ai-hint",
            "Conversations appear here until you close this window.",
          ),
        );
    }
    function compose() {
      if (!current) return;
      const note = current.note;
      if (current.mode === "overview" && !current.source) current.mode = "rag";
      mode.replaceChildren(
        ...choices
          .filter(([id]) =>
            note
              ? ["rag", "extract"].includes(id)
              : id !== "overview" || current.source,
          )
          .map(([id, name]) => option(id, name)),
      );
      mode.value = current.mode;
      scope.replaceChildren(
        option("", "All files"),
        ...documents.map((d) => option(d.name, d.name)),
      );
      if (current.source && !documents.some((d) => d.name === current.source)) {
        scope.append(option(current.source, "Missing · " + current.source));
      }
      scope.value = current.source;
      scope.hidden = !!note || current.mode === "chat";
      hybridLabel.hidden =
        !!note || ["chat", "extract", "overview"].includes(current.mode);
      hybrid.checked = current.hybrid;
      attached.replaceChildren();
      attached.hidden = !note;
      if (note)
        attached.append(
          icon("paper", 15),
          el(
            "span",
            null,
            note.name + " · " + note.text.length + " characters",
          ),
          button(
            "Detach note",
            "close",
            () => {
              current.note = null;
              current.source = "";
              compose();
              if (!current.items.length) drawChat();
            },
            "icon-only",
          ),
        );
      field.placeholder = note
        ? "Ask about the attached text…"
        : {
            chat: "Message your local model…",
            rag: "Ask a question about your files…",
            agent: "What should Astra research?",
            overview: "What should the overview focus on?",
            extract: "Find key passages without a model…",
            search: "Search words or use quotes for \"exact phrases\"…",
          }[current.mode];
      field.value = current.question;
      send.disabled = !!pending || !current.question.trim();
      erase.hidden = download.hidden = page !== "chat" || !current.items.length;
    }
    function view(next) {
      page = next;
      root.classList.remove("nav-open");
      root.dataset.page = next;
      title.textContent = {
        chat: "Assistant",
        library: "Library",
        models: "Models",
      }[next];
      composer.hidden = next !== "chat";
      body.replaceChildren();
      updateNav();
      compose();
      if (next === "chat") drawChat();
      else if (next === "library") drawLibrary();
      else drawModels();
      if (!pending)
        tell(
          available
            ? ""
            : "Open the desktop with python3 ai/server.py to use AI features.",
        );
    }
    function attach(item) {
      if (pending) {
        tell("Wait for the current operation or cancel it first.", true);
        return;
      }
      if (
        item?.note &&
        (!item.note.text.trim() || item.note.text.length > 12000)
      ) {
        tell("Select between 1 and 12,000 characters in Notepad.", true);
        return;
      }
      start();
      if (item?.note) {
        current.note = item.note;
        current.mode = activeModel()?.online ? "rag" : "extract";
      }
      if (item?.question) {
        current.question = item.question.slice(0, 2000);
        if (!item.note && !item.source && activeModel()?.online)
          current.mode = "chat";
      }
      if (item?.source) {
        current.source = item.source;
        current.hybrid = !!item.hybrid;
      }
      view("chat");
      field.focus();
    }
    function drawChat() {
      body.replaceChildren();
      if (!current.items.length) {
        const landing = el("div", "ai-landing"),
          orb = el("div", "ai-orb");
        orb.append(icon("assistant", 40));
        const note = current.note,
          model = activeModel(),
          selected = current.mode !== "chat" && current.source;
        landing.append(
          orb,
          el(
            "h1",
            null,
            note
              ? "Your note is attached"
              : selected
                ? "Ask about this file"
                : "How can I help?",
          ),
          el(
            "p",
            null,
            note
              ? "Only the attached text will be used. It stays out of your library."
              : selected
                ? selected
                : model?.online
                  ? "Ask your local model or work with sources from your library."
                  : "Search your files and extract passages offline, or connect a local model.",
          ),
        );
        const cards = el("div", "ai-cards");
        const suggestions = note
          ? [
              [
                "Key passages",
                "library",
                () => {
                  current.mode = "extract";
                  current.question = "Extract the key passages.";
                  compose();
                  field.focus();
                },
              ],
              [
                "Summarize",
                "notes",
                () => {
                  current.mode = "rag";
                  current.question =
                    "Summarize this note in three concise points.";
                  compose();
                  field.focus();
                },
              ],
            ]
          : selected
            ? [
                [
                  "Overview",
                  "library",
                  () => {
                    current.mode = "overview";
                    current.question =
                      "Summarize the main points with source citations.";
                    compose();
                    field.focus();
                  },
                ],
                [
                  "Find passages",
                  "search",
                  () => {
                    current.mode = "search";
                    compose();
                    field.focus();
                  },
                ],
                ["Change file", "files", () => view("library")],
              ]
            : [
                ["Import a file", "upload", () => pick.click()],
                ["Browse library", "library", () => view("library")],
                [
                  model?.online ? "Start chatting" : "Set up models",
                  "models",
                  () => {
                    if (!model?.online) view("models");
                    else {
                      current.mode = "chat";
                      compose();
                      field.focus();
                    }
                  },
                ],
              ];
        for (const [name, symbol, fn] of suggestions)
          cards.append(button(name, symbol, fn));
        landing.append(cards);
        body.append(landing);
      } else {
        const feed = el("div", "ai-feed");
        for (const row of current.items) {
          feed.append(el("div", "ai-prompt", row.question));
          const entry = el("article", "ai-message"),
            heading = el("div", "ai-message-label");
          heading.append(
            icon("assistant", 18),
            el("strong", null, row.model || "Local search"),
            el(
              "span",
              null,
              choices.find(([id]) => id === row.mode)?.[1] || row.mode,
            ),
            button(
              "Save answer to Documents",
              "notes",
              () => {
                try {
                  const name = saveAnswer(markdown(row));
                  if (name)
                    tell("Saved Documents/" + name + " in this browser.");
                } catch (error) {
                  tell(error.message, true);
                }
              },
              "icon-only",
            ),
            button(
              "Copy answer",
              "copy",
              async () => {
                try {
                  await navigator.clipboard.writeText(
                    row.evidence_preview || row.answer,
                  );
                  tell("Answer copied.");
                } catch {
                  tell(
                    "Clipboard unavailable. Select the text to copy it.",
                    true,
                  );
                }
              },
              "icon-only",
            ),
          );
          entry.append(heading);
          if (row.trace)
            entry.append(el("p", "ai-hint", row.trace.join(" → ")));
          if (row.evidence_preview) {
            entry.append(
              el(
                "p",
                "ai-hint",
                "The model supplied no matching citations. Showing direct excerpts.",
              ),
              el("div", "ai-text", row.evidence_preview),
            );
            const draft = el("details");
            draft.append(
              el("summary", null, "Review uncited model draft"),
              el("p", "ai-text", row.answer),
            );
            entry.append(draft);
          } else if (row.answer) entry.append(el("div", "ai-text", row.answer));
          for (const notice of [row.notice, row.retrieval_notice])
            if (notice) entry.append(el("p", "ai-hint", notice));
          for (const source of row.sources || []) {
            const d = el("details");
            d.append(
              el(
                "summary",
                null,
                "[" + source.id + "] " + source.name + " · " + source.chunk,
              ),
              el("p", "ai-text", source.text),
            );
            if (row.mode === "search") d.open = true;
            entry.append(d);
          }
          feed.append(entry);
        }
        body.append(feed);
        body.scrollTop = body.scrollHeight;
      }
    }
    function submit() {
      const q = field.value.trim();
      if (!q || pending) return;
      const thread = current,
        type = thread.mode,
        config = profile();
      if (type !== "chat" && !thread.note && !documents.length) {
        view("library");
        tell("Import a file, then ask about it.");
        return;
      }
      const payload = {
        ...config,
        question: q,
        semantic: type !== "chat" && thread.hybrid,
      };
      if (type === "chat") {
        payload.grounded = false;
        const session = JSON.stringify(config);
        payload.history = thread.items
          .filter((item) => item.mode === "chat" && item.session === session)
          .slice(-4)
          .map((r) => ({
            question: r.question,
            answer: r.answer.slice(0, 4000),
          }));
      } else if (thread.note) payload.note = thread.note;
      else if (thread.source) payload.source = thread.source;
      if (type === "extract") payload.extract = true;
      if (type === "overview") {
        payload.overview = true;
        payload.extract = !activeModel()?.online;
      }
      run(
        type === "agent"
          ? "Planning and reviewing evidence…"
          : "Working locally…",
        async (signal) => {
          const result = await api(
            ["agent", "search"].includes(type) ? type : "ask",
            payload,
            signal,
          );
          if (type === "search")
            result.answer = result.sources.length
              ? count(result.sources.length, "matching passage")
              : "No matching passages.";
          thread.items.push({
            ...result,
            question: q,
            mode: result.mode || type,
            session: JSON.stringify(config),
          });
          if (thread.items.length > 40) thread.items.shift();
          thread.question = "";
          view("chat");
          tell(
            result.mode === "chat"
              ? "Up to four prior chat turns are included."
              : "",
          );
        },
      );
    }
    async function refreshDocs(signal) {
      const r = await api("documents", undefined, signal);
      documents = r.documents;
    }
    function importOne(name, data) {
      if (
        pending ||
        !confirm(
          "Index " +
            name +
            " on this computer? This replaces an existing document with the same name.",
        )
      )
        return;
      run("Indexing locally…", async (signal) => {
        const result = await api(
          "ingest",
          { ...profile(), name, ...data, semantic: current.hybrid },
          signal,
        );
        await refreshDocs(signal);
        if (current.items.length || current.note) newThread();
        current.source = result.name;
        current.mode = "rag";
        current.hybrid = result.semantic;
        view("chat");
        tell(
          "Indexed " +
            name +
            " · " +
            count(result.chunks, "passage") +
            ". Ask about this file below.",
        );
      });
    }
    pick.onchange = () => {
      const f = pick.files[0];
      pick.value = "";
      if (!f) return;
      if (f.size > 3 * 1024 * 1024) {
        tell("Choose a file under 3 MiB.", true);
        return;
      }
      const reader = new FileReader();
      reader.onerror = () => tell("Unable to read file.", true);
      reader.onload = () =>
        importOne(f.name, { file: String(reader.result).split(",")[1] });
      reader.readAsDataURL(f);
    };
    function section(heading, description) {
      const section = el("div", "ai-section");
      section.append(el("h2", null, heading), el("p", "ai-hint", description));
      body.append(section);
      return section;
    }
    function drawLibrary() {
      const wrap = section(
        "Your library",
        "Only files you import are indexed. PDF, DOCX, text and code · 3 MiB per file · 120,000 characters.",
      );
      const bar = el("div", "ai-row"),
        hybridToggle = el("input"),
        label = el("label", "ai-hybrid", "Index with embeddings");
      hybridToggle.type = "checkbox";
      hybridToggle.checked = current.hybrid;
      hybridToggle.onchange = () => {
        current.hybrid = hybridToggle.checked;
      };
      label.prepend(hybridToggle);
      bar.append(
        button("Import a file", "upload", () => pick.click(), "primary"),
        label,
        button(
          "Refresh library",
          "refresh",
          () =>
            run("Refreshing…", async (signal) => {
              await refreshDocs(signal);
              view("library");
              tell("");
            }),
          "icon-only",
        ),
      );
      const filter = el("input", "ai-file-filter");
      filter.type = "search";
      filter.placeholder = "Filter files and notes by name";
      filter.setAttribute("aria-label", filter.placeholder);
      const indexed = el("h3"), notes = el("h3");
      const empty = el("p", "ai-blank");
      const rows = [];
      const normalize = (value) => value.normalize("NFKC").toLowerCase();
      function addRow(line, name, group) {
        rows.push({line, key: normalize(name), group});
        wrap.append(line);
      }
      function applyFilter() {
        const term = normalize(filter.value.trim());
        let filesFound = 0, notesFound = 0;
        for (const row of rows) {
          row.line.hidden = !row.key.includes(term);
          if (!row.line.hidden) {
            if (row.group === indexed) filesFound++;
            else notesFound++;
          }
        }
        indexed.textContent = "Indexed files · " + filesFound;
        notes.textContent = "Desktop notes · " + notesFound;
        empty.hidden = !!(filesFound || (term && notesFound));
        empty.textContent = term ? "No matching files or notes." :
          "Import a file or choose a desktop note below.";
      }
      filter.oninput = applyFilter;
      filter.onkeydown = (event) => {
        if (event.key === "Escape") {
          filter.value = "";
          applyFilter();
        }
      };
      wrap.append(bar, filter, indexed, empty);
      for (const doc of documents) {
        const line = el("div", "ai-doc"),
          name = el("div");
        name.append(
          el("strong", null, doc.name),
          el(
            "small",
            null,
            count(doc.chunks, "passage") +
              " · " +
              count(doc.embedded, "vector"),
          ),
        );
        const update = () =>
          run("Refreshing vectors…", async (signal) => {
            await api("reindex", { ...profile(), name: doc.name }, signal);
            await refreshDocs(signal);
            current.hybrid = true;
            view("library");
            tell("Reindexed " + doc.name + ".");
          });
        const remove = () => {
          if (
            confirm(
              "Remove " +
                doc.name +
                " from the index? The original file is unchanged.",
            )
          ) {
            run("Removing…", async (signal) => {
              await api("delete", { name: doc.name }, signal);
              await refreshDocs(signal);
              view("library");
              tell(
                "Removed from the index. Earlier answers remain in this session.",
              );
            });
          }
        };
        line.append(
          icon("paper"),
          name,
          button("Ask", null, () =>
            attach({ source: doc.name, hybrid: current.hybrid }),
          ),
          button("Reindex " + doc.name, "refresh", update, "icon-only"),
          button("Remove " + doc.name, "trash", remove, "icon-only"),
        );
        addRow(line, doc.name, indexed);
      }
      wrap.append(notes);
      for (const [dir, files] of Object.entries(desktopFiles())) {
        for (const [name, text] of Object.entries(files)) {
          if (typeof text !== "string") continue;
          const line = el("div", "ai-doc"),
            path = dir + "/" + name;
          line.append(
            icon("notes"),
            el("div", null, path),
            button("Attach", null, () =>
              attach({ note: { name: path, text } }),
            ),
            button("Index", null, () => importOne(path, { text })),
          );
          addRow(line, path, notes);
        }
      }
      applyFilter();
    }
    function drawModels() {
      const wrap = section(
        "Local models",
        "Select a server and a chat model for this browser tab. The same choice applies to Command Center.",
      );
      const providers = select("Model provider"),
        models = select("Chat model"),
        information = el("div", "ai-info");
      providers.replaceChildren(
        ...profiles.map((p) =>
          option(p.id, p.label + (p.online ? " · connected" : " · offline")),
        ),
      );
      providers.value = saved.provider || "";
      const choose = () => {
        const p = profiles.find((p) => p.id === providers.value);
        if (!p) return;
        const names = [...new Set([...p.models, p.chat_model].filter(Boolean))];
        models.replaceChildren(...names.map((n) => option(n, n)));
        models.value =
          (p.id === saved.provider && names.includes(saved.model)
            ? saved.model
            : null) ||
          p.chat_model ||
          names[0] ||
          "";
        information.replaceChildren(
          el(
            "p",
            null,
            "Embeddings · " + (p.embedding_model || "Not configured"),
          ),
          el(
            "p",
            null,
            "Vision · " + (p.vision_model || "Selected chat model"),
          ),
          el(
            "p",
            null,
            p.online
              ? count(p.models.length, "model") +
                  " reported by the server. Choose a chat-capable model."
              : "Server offline. Keyword search and excerpts still work.",
          ),
        );
      };
      providers.onchange = choose;
      choose();
      wrap.append(
        el("h3", null, "Provider"),
        providers,
        el("h3", null, "Chat model"),
        models,
        information,
      );
      const bar = el("div", "ai-row");
      bar.append(
        button(
          "Use model",
          "check",
          () => {
            if (!providers.value || !models.value) {
              tell("Select an available model.", true);
              return;
            }
            saved = { provider: providers.value, model: models.value };
            try {
              sessionStorage.setItem("astra.profile", JSON.stringify(saved));
            } catch {}
            modelSummary();
            view("chat");
            tell("Using " + saved.model + " for this tab.");
          },
          "primary",
        ),
        button("Refresh", "refresh", sync),
      );
      wrap.append(
        bar,
        el("h3", null, "Connect a server"),
        el(
          "p",
          "ai-hint",
          "Start Ollama on this computer and install your preferred model. For a local OpenAI-compatible server such as LM Studio, set the endpoint before starting AstraOS.",
        ),
        el(
          "pre",
          "ai-code",
          "ASTRA_OPENAI_BASE=http://127.0.0.1:1234/v1 python3 ai/server.py",
        ),
        el(
          "p",
          "ai-hint",
          "Only trusted local servers should be configured. Model capabilities vary. Reindex files after changing the embedding model.",
        ),
      );
    }
    function sync() {
      run("Checking local services…", async (signal) => {
        const [data] = await Promise.all([
          api("providers", undefined, signal),
          refreshDocs(signal),
        ]);
        profiles = data.profiles;
        const p =
          activeModel() ||
          profiles.find((m) => m.id === data.default) ||
          profiles[0];
        const previous = saved.provider === p.id ? saved.model : null;
        const installed = p.models.find(
          (name) => !/(embed|rerank)/i.test(name),
        );
        const chosen = previous || p.chat_model || installed;
        saved = { provider: p.id };
        if (chosen) saved.model = chosen;
        modelSummary();
        view(page);
        tell("");
      });
    }
    w.load = attach;
    w.focusInput = () => {
      if (pending) return;
      view("chat");
      field.focus();
    };
    w.dispose = () => {
      disposed = true;
      pending?.abort();
      history.length = 0;
    };
    cancel.hidden = true;
    modelSummary();
    start();
    if (initial) attach(initial);
    sync();
  }
  window.AstraAI = { mount, profile };
})();
