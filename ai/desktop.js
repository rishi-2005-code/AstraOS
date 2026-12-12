/* Fixed artwork only. All document and model output is rendered as text. */
(() => {
  const paths = {
    assistant:
      "M12 3c1.5 5.8 3.2 7.5 9 9-5.8 1.5-7.5 3.2-9 9-1.5-5.8-3.2-7.5-9-9 5.8-1.5 7.5-3.2 9-9ZM19 2v5m-2.5-2.5h5",
    command: "m12 2 9 5v10l-9 5-9-5V7Zm0 5 4.5 2.5v5L12 17l-4.5-2.5v-5Z",
    files: "M3 19V5h6l2 3h10v11H3Zm0-8h18",
    notes: "M5 3h14v18H5ZM3 7h4M3 12h4M3 17h4M10 9h6M10 13h5",
    calc: "M5 2h14v20H5ZM8 6h8v3H8Zm0 7h.2m3.7 0h.2m3.7 0h.2M8 17h.2m3.7 0h.2m3.7 0h.2",
    settings:
      "M4 6h4m4 0h8M4 12h10m4 0h2M4 18h1m4 0h11M8 6a2 2 0 1 0 4 0 2 2 0 1 0-4 0m6 6a2 2 0 1 0 4 0 2 2 0 1 0-4 0M5 18a2 2 0 1 0 4 0 2 2 0 1 0-4 0",
    terminal: "M2 4h20v16H2Zm4 5 3 3-3 3m6 0h5",
    browser:
      "M2 12a10 10 0 1 0 20 0 10 10 0 1 0-20 0Zm0 0h20M12 2c-6 5-6 15 0 20 6-5 6-15 0-20Z",
    about: "M2 12a10 10 0 1 0 20 0 10 10 0 1 0-20 0Zm10-1v6m0-10v.5",
    menu: "M4 6h16M4 12h16M4 18h16",
    plus: "M12 4v16M4 12h16",
    send: "M12 20V4m-7 7 7-7 7 7",
    stop: "M6 6h12v12H6Z",
    down: "M12 3v13m-5-5 5 5 5-5M4 16v5h16v-5",
    paper: "M4 3h10l6 6v12H4Zm10 0v6h6M8 13h8M8 17h5",
    upload: "M12 16V3m-5 5 5-5 5 5M4 16v5h16v-5",
    library: "M4 4v16M8 4v16M12 4v16m4-15 4 14",
    chat: "M3 4h18v13H9l-6 4ZM8 9h8M8 13h5",
    models: "m12 3 10 5-10 5L2 8Zm-10 9 10 5 10-5M2 16l10 5 10-5",
    search: "M3 10a7 7 0 1 0 14 0 7 7 0 1 0-14 0Zm12 5 6 6",
    close: "m6 6 12 12M6 18 18 6",
    arrow: "M4 12h16m-6-6 6 6-6 6",
    start: "M3 3h7v7H3Zm11 0h7v7h-7ZM3 14h7v7H3Zm11 0h7v7h-7Z",
    copy: "M8 8h12v13H8ZM4 16V3h12",
    check: "m4 12 5 5L20 6",
    refresh: "M20 8V3m0 5h-5m5 0a9 9 0 1 0 .5 7",
    trash: "M3 6h18M6 6l1 15h10l1-15m-9 0V3h6v3m-5 4v7m4-7v7",
    attach: "m20 11-8 8a6 6 0 0 1-8-8l8-8a4 4 0 0 1 6 6l-8 8a2 2 0 0 1-3-3l8-8",
  };
  window.astraIcon = function (name, size = 18) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    const path = document.createElementNS(svg.namespaceURI, "path");
    for (const [k, v] of Object.entries({
      viewBox: "0 0 24 24",
      width: size,
      height: size,
      fill: "none",
      stroke: "currentColor",
      "stroke-width": "1.7",
      "stroke-linecap": "round",
      "stroke-linejoin": "round",
      "aria-hidden": "true",
    }))
      svg.setAttribute(k, v);
    path.setAttribute("d", paths[name] || paths.about);
    svg.append(path);
    return svg;
  };
})();
