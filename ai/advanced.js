/* Advanced capabilities, invoked only from explicit desktop controls. */
(() => {
  "use strict";
  const node = (tag, text) => {
    const e = document.createElement(tag);
    if (text !== undefined) e.textContent = text;
    return e;
  };
  const btn = (label, fn) => {
    const b = node("button", label);
    b.type = "button";
    b.className = "tool";
    b.onclick = fn;
    return b;
  };
  const input = (placeholder) => {
    const x = node("input");
    x.placeholder = placeholder;
    x.setAttribute("aria-label", placeholder);
    return x;
  };
  const select = () => node("select");
  const option = (value, label) => {
    const o = node("option", label);
    o.value = value;
    return o;
  };
  async function request(path, data) {
    if (location.protocol !== "http:" || location.hostname !== "127.0.0.1")
      throw Error("Open the local AI server at http://127.0.0.1:8765.");
    if (
      data &&
      ["vision", "agent", "action-plan", "scan-explain"].includes(path)
    ) {
      data = { ...data, ...window.AstraAI.profile() };
    }
    const r = await fetch(
      "/api/" + path,
      data === undefined
        ? { cache: "no-store" }
        : {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data),
          },
    );
    const body = await r.json();
    if (!r.ok) throw Error(body.error || "Request failed");
    return body;
  }
  async function base64(blob, limit) {
    if (!blob || blob.size > limit)
      throw Error("Choose a file within the size limit.");
    return await new Promise((resolve, reject) => {
      const r = new FileReader();
      r.onerror = () => reject(Error("File read failed"));
      r.onload = () => resolve(String(r.result).split(",")[1]);
      r.readAsDataURL(blob);
    });
  }
  function mount(w, openApp) {
    const root = node("div");
    root.className = "pad";
    w.body.replaceChildren(root);
    const result = node("div");
    result.className = "command-result";
    function display(response) {
      if (typeof response === "string") {
        result.textContent = response;
        return;
      }
      if (!response.answer) {
        result.textContent = response.text || JSON.stringify(response, null, 2);
        return;
      }
      result.replaceChildren(
        node("strong", response.model || "Astra"),
        node("p", response.evidence_preview || response.answer),
      );
      if (response.evidence_preview) {
        const draft = node("details");
        draft.append(
          node("summary", "Review uncited model draft"),
          node("p", response.answer),
        );
        result.append(
          node(
            "small",
            "Showing excerpts because the model supplied no matching citations.",
          ),
          draft,
        );
      }
      for (const info of [response.notice, response.retrieval_notice])
        if (info) result.append(node("small", info));
      for (const source of response.sources || []) {
        const details = node("details");
        details.append(
          node(
            "summary",
            "[" + source.id + "] " + source.name + " · " + source.chunk,
          ),
          node("p", source.text),
        );
        result.append(details);
      }
    }
    result.setAttribute("aria-live", "polite");
    let busy = false,
      lastAnswer = "",
      lastScan = null;
    async function run(fn) {
      if (busy) return;
      busy = true;
      result.textContent = "Working…";
      try {
        const r = await fn();
        if (r !== undefined) {
          display(r);
          if (r.answer) lastAnswer = r.evidence_preview || r.answer;
          if (r.kind && Array.isArray(r.flags)) lastScan = r;
        }
      } catch (e) {
        result.textContent = e.message || String(e);
      } finally {
        busy = false;
      }
    }
    function section(title, description, ...children) {
      const s = node("section");
      s.style.cssText = "padding:12px 0;border-bottom:1px solid #8296b544";
      s.append(node("h3", title), node("p", description), ...children);
      root.append(s);
    }
    const question = node("textarea");
    question.placeholder = "Question, image prompt or action request";
    question.setAttribute("aria-label", "Question");
    question.rows = 3;
    question.maxLength = 2000;
    question.style.cssText = "width:100%;background:transparent;color:inherit";
    root.append(
      node("h2", "✦ Astra Command Center"),
      node(
        "p",
        "Local AI, research, voice, device controls and security triage.",
      ),
      question,
      btn("Open draft in Assistant", () => {
        if (!question.value.trim()) {
          result.textContent = "Type a question or transcribe audio first.";
          return;
        }
        openApp("assistant", { question: question.value });
      }),
      result,
    );
    const hybrid = node("input");
    hybrid.type = "checkbox";
    const label = node("label", " Hybrid retrieval");
    label.prepend(hybrid);
    section(
      "Agentic research",
      "Planner → retrieval → answer writer → reviewer. Evidence IDs are returned with the answer.",
      label,
      btn("Research documents", () =>
        run(() =>
          request("agent", {
            question: question.value,
            semantic: hybrid.checked,
          }),
        ),
      ),
    );
    const image = node("input");
    image.type = "file";
    image.accept = "image/png,image/jpeg";
    section(
      "Vision",
      "Select a PNG or JPEG up to 2 MiB. A local vision model interprets it.",
      image,
      btn("Analyze image", () =>
        run(async () =>
          request("vision", {
            question: question.value || "Describe this image",
            image: await base64(image.files[0], 2 * 1024 * 1024),
          }),
        ),
      ),
    );
    let recorder = null,
      stream = null,
      timer = null,
      chunks = [];
    const record = btn("Record microphone", async () => {
      if (busy || recorder || record.disabled) return;
      record.disabled = true;
      try {
        if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder)
          throw Error("Microphone recording unavailable in this browser");
        stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        if (!w.el.isConnected) {
          stream.getTracks().forEach((t) => t.stop());
          stream = null;
          return;
        }
        recorder = new MediaRecorder(stream);
        chunks = [];
        let size = 0;
        recorder.ondataavailable = (e) => {
          size += e.data.size;
          if (size <= 4 * 1024 * 1024) chunks.push(e.data);
          else if (recorder?.state === "recording") recorder.stop();
        };
        recorder.onstop = () => {
          const type = recorder.mimeType;
          clearTimeout(timer);
          stream.getTracks().forEach((t) => t.stop());
          stream = null;
          recorder = null;
          record.disabled = false;
          stop.disabled = true;
          if (!w.el.isConnected) return;
          if (size > 4 * 1024 * 1024) {
            result.textContent = "Recording too large";
            return;
          }
          const blob = new Blob(chunks, { type });
          chunks = [];
          run(async () => {
            const data = await request("speech", {
              audio: await base64(blob, 4 * 1024 * 1024),
            });
            question.value = data.text;
            return (
              "Transcription ready. Review it before asking or running an action.\n" +
              data.text
            );
          });
        };
        recorder.start(250);
        record.disabled = true;
        stop.disabled = false;
        result.textContent = "Recording, up to 25 seconds…";
        timer = setTimeout(() => {
          if (recorder?.state === "recording") recorder.stop();
        }, 25000);
      } catch (e) {
        record.disabled = false;
        stream?.getTracks().forEach((t) => t.stop());
        stream = null;
        recorder = null;
        result.textContent = e.message;
      }
    });
    const stop = btn("Stop and transcribe", () => {
      if (recorder?.state === "recording") recorder.stop();
    });
    stop.disabled = true;
    const audio = node("input");
    audio.type = "file";
    audio.accept = ".wav,.webm,.ogg";
    const speak = btn("Speak last answer (local voice)", () => {
      if (!lastAnswer) {
        result.textContent = "Ask the assistant first.";
        return;
      }
      const synth = window.speechSynthesis;
      const voice = synth?.getVoices().find((v) => v.localService);
      if (!voice) {
        result.textContent = "No local system speech voice is available.";
        return;
      }
      const utterance = new SpeechSynthesisUtterance(lastAnswer);
      utterance.voice = voice;
      synth.cancel();
      synth.speak(utterance);
    });
    section(
      "JARVIS voice",
      "Microphone access is explicit. Whisper transcription requires a downloaded local model. Speech output uses a local browser voice when available.",
      record,
      stop,
      audio,
      btn("Transcribe audio file", () =>
        run(async () => {
          const d = await request("speech", {
            audio: await base64(audio.files[0], 4 * 1024 * 1024),
          });
          question.value = d.text;
          return d;
        }),
      ),
      speak,
      btn("Stop speaking", () => window.speechSynthesis?.cancel()),
    );
    const url = input("URL to inspect (not opened)"),
      file = node("input");
    file.type = "file";
    section(
      "Security center",
      "Static indicators, file hashes and suspicious extensions. Not a replacement for antivirus.",
      url,
      btn("Inspect URL", () =>
        run(() => request("scan-url", { url: url.value })),
      ),
      file,
      btn("Inspect file", () =>
        run(async () =>
          request("scan-file", {
            name: file.files[0]?.name,
            data: await base64(file.files[0], 2 * 1024 * 1024),
          }),
        ),
      ),
      btn("Explain last scan with AI", () =>
        run(() => {
          if (!lastScan) throw Error("Run a scan first.");
          return request("scan-explain", {
            report: { kind: lastScan.kind, flags: lastScan.flags },
          });
        }),
      ),
    );
    const system = select(),
      lights = select(),
      lightAction = select();
    for (const a of ["status", "on", "off"]) lightAction.append(option(a, a));
    async function refresh() {
      const d = await request("actions");
      system.replaceChildren(
        ...Object.entries(d.system).map(([v, l]) => option(v, l)),
      );
      lights.replaceChildren(...d.lights.map((v) => option(v, v)));
      if (!d.lights.length) lights.append(option("", "No configured lights"));
      return "Choose a tool below. Actions require confirmation.";
    }
    async function confirmed(path, data) {
      const p = await request(path, data);
      if (
        !confirm(
          "Execute this exact action?\n" +
            p.description +
            "\nExpires in " +
            p.expires_seconds +
            " seconds.",
        )
      ) {
        await request("action-cancel", { token: p.token });
        return "Cancelled; no action executed.";
      }
      return request("action-execute", { token: p.token });
    }
    section(
      "System control",
      "The model may propose an allowlisted action, but only your confirmation authorizes execution.",
      btn("Load actions", () => run(refresh)),
      system,
      btn("Run selected action", () =>
        run(() => confirmed("action-propose", { action: system.value })),
      ),
      btn("Plan action from question", () =>
        run(() => confirmed("action-plan", { question: question.value })),
      ),
    );
    section(
      "Smart home",
      "Home Assistant lighting only. No locks, alarms, heaters, appliances or other device domains.",
      lights,
      lightAction,
      btn("Control light", () =>
        run(() =>
          confirmed("action-propose", {
            action: lightAction.value,
            entity: lights.value,
          }),
        ),
      ),
    );
    const observer = new MutationObserver(() => {
      if (!w.el.isConnected) {
        if (recorder?.state === "recording") recorder.stop();
        stream?.getTracks().forEach((t) => t.stop());
        clearTimeout(timer);
        window.speechSynthesis?.cancel();
        observer.disconnect();
      }
    });
    observer.observe(w.el.parentNode, { childList: true });
    run(refresh);
  }
  window.AstraAdvanced = { mount };
})();
