/* Astra AI: same-origin local API, explicit document imports, safe text rendering. */
(() => {
  "use strict";
  const el = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  const button = (text, fn) => {
    const b = el("button", text, "tool");
    b.type = "button";
    b.addEventListener("click", fn);
    return b;
  };
  async function api(path, data, signal) {
    if (location.protocol !== "http:" || location.hostname !== "127.0.0.1") {
      throw new Error("Start python3 ai/server.py and open http://127.0.0.1:8765.");
    }
    const response = await fetch("/api/" + path, {
      ...(data === undefined ? {} : {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)}),
      signal, cache:"no-store"
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Local AI request failed");
    return result;
  }
  function mount(w, desktopFiles) {
    const root = el("div",null,"pad astra-ai");
    w.body.replaceChildren(root);
    const title = el("h2","✦ Astra Intelligence");
    const status = el("p","Checking local AI…","muted");
    const info = el("p","Private by design: only documents you explicitly import enter the local knowledge base. No cloud API or automatic system actions.","muted");
    const notice = el("p","");
    notice.setAttribute("role","status");
    const options = el("div",null,"toolbar");
    const mode = el("select");
    mode.setAttribute("aria-label","Assistant mode");
    for (const [value,label] of [["rag","Ask documents (RAG)"],["search","Search documents (no LLM)"],["chat","General AI chat"]]) {
      const option = el("option",label); option.value = value; mode.append(option);
    }
    const semantic = el("input"); semantic.type = "checkbox";
    const semanticLabel = el("label"," Hybrid vector search"); semanticLabel.prepend(semantic);
    options.append(mode,semanticLabel);
    const question = el("textarea"); question.placeholder = "Ask a question or search your knowledge base…";
    question.setAttribute("aria-label","Question"); question.maxLength = 2000; question.rows = 3;
    question.style.cssText = "width:100%;padding:10px;background:transparent;color:inherit;border:1px solid #9eabc388;border-radius:8px;resize:vertical";
    const answer = el("div",null,"ai-answer");
    answer.setAttribute("aria-live","polite");
    const list = el("div");
    const select = el("select");
    select.setAttribute("aria-label","Virtual desktop document");
    let virtual = [];
    function refreshVirtual() {
      virtual = Object.entries(desktopFiles()).flatMap(([dir,docs]) =>
        Object.entries(docs).filter(([,body])=>typeof body==="string").map(([name,body])=>({name:dir+"/"+name,body})));
      select.replaceChildren(...virtual.map((item,i)=>{
        const option = el("option",item.name); option.value = i; return option;
      }));
    }
    const busyControls = [];
    let pending = null;
    function working(flag) {
      busyControls.forEach(b=>b.disabled=flag);
      cancel.disabled = !flag;
    }
    async function job(fn) {
      if (pending) return;
      const controller = new AbortController();
      pending = controller; working(true); notice.textContent = "Working locally…";
      try { await fn(controller.signal); notice.textContent = "Ready"; }
      catch (e) { notice.textContent = e.name==="AbortError"?"Cancelled in browser; an in-progress model request may still finish.":e.message; }
      finally { pending = null; working(false); }
    }
    async function refresh(signal) {
      const data = await api("documents",undefined,signal);
      list.replaceChildren();
      if (!data.documents.length) list.append(el("p","No documents indexed yet.","muted"));
      for (const doc of data.documents) {
        const row = el("div",null,"toolbar");
        row.append(el("span",doc.name+" · "+doc.chunks+" chunks · "+doc.embedded+" vectors"));
        const remove=button("Remove",()=>{if(confirm("Delete "+doc.name+" from the knowledge base?"))job(async s=>{await api("delete",{name:doc.name},s);await refresh(s)})});
        row.append(remove); list.append(row);
      }
    }
    async function check(signal) {
      const data = await api("status",undefined,signal);
      status.textContent = data.online ? "Ollama connected · "+data.chat_model+" · "+data.embedding_model : "Ollama offline · keyword search still available";
      await refresh(signal);
    }
    async function ingest(name,text,signal) {
      if (text.length>120000) throw new Error("Maximum document length is 120,000 characters.");
      if (!confirm("Index "+name+" locally? A document with the same name will be replaced.")) return;
      await api("ingest",{name,text,semantic:semantic.checked},signal);
      await refresh(signal);
    }
    function show(result) {
      answer.replaceChildren();
      if (result.answer) {
        const p=el("p",result.answer); p.style.whiteSpace="pre-wrap"; answer.append(p);
      }
      if (result.mode) answer.append(el("small",result.mode==="rag"?"Model: "+result.model:result.mode,"muted"));
      const sources = result.sources || [];
      answer.append(el("h3",sources.length?"Retrieved evidence":"No retrieved evidence"));
      for(const source of sources) {
        const detail=el("details"); detail.style.margin="8px 0";
        const summary=el("summary","["+source.id+"] "+source.name+" · chunk "+source.chunk);
        const excerpt=el("p",source.text); excerpt.style.whiteSpace="pre-wrap";
        detail.append(summary,excerpt); answer.append(detail);
      }
    }
    const ask = button("Ask / Search",()=>job(async signal=>{
      const q=question.value.trim(); if(!q) throw new Error("Enter a question first.");
      answer.replaceChildren(el("p","Retrieving / generating…","muted"));
      const result = await api(mode.value==="search"?"search":"ask",{question:q,semantic:semantic.checked,grounded:mode.value!=="chat"},signal);
      show(result);
    }));
    const cancel = button("Cancel",()=>pending?.abort());
    cancel.disabled=true;
    const refreshButton=button("Refresh status",()=>job(check));
    const add=button("Import selected desktop file",()=>job(async signal=>{
      const item=virtual[Number(select.value)];
      if(!item)throw new Error("No virtual file selected.");
      await ingest(item.name,item.body,signal);
    }));
    const upload=button("Import text file",()=>{
      if(pending)return;
      const input=el("input"); input.type="file"; input.accept=".txt,.md,.csv,.json,.log,text/plain";
      input.onchange=()=>{const file=input.files[0];if(file)job(async signal=>{
        if(file.size>480000)throw new Error("File too large.");
        await ingest(file.name,await file.text(),signal);
      })}; input.click();
    });
    busyControls.push(ask,refreshButton,add,upload);
    const importbar=el("div",null,"toolbar");
    refreshVirtual();
    importbar.append(select,button("Refresh desktop files",refreshVirtual),add,upload);
    const actions=el("div",null,"toolbar"); actions.append(ask,cancel,refreshButton);
    root.append(title,status,info,options,question,actions,notice,answer,el("h3","Knowledge base"),importbar,list);
    job(check);
  }
  window.AstraAI = {mount};
})();
