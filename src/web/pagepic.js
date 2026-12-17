/* Picture after the page title, with an Expand button that opens the full-size (HD) picture.
   Self-contained: it adds itself after the first <h1> of whichever page loads it, so every page just includes this script.
   The pictures are external_config/page_picture/picture.jpg (small) and picture_hd.png (full size): replace the files to change them. */
(function () {
  if (self !== top) { document.documentElement.classList.add("framed"); return; }     // not inside the Home panel's frame
  var h1 = document.querySelector("h1");
  if (!h1) return;
  var base = (document.currentScript && document.currentScript.src || "").replace(/[^\/]*$/, "") + "page_picture/";
  var btn = document.createElement("button");
  btn.type = "button"; btn.className = "pagepic"; btn.title = "Expand the picture"; btn.setAttribute("aria-label", "Expand the picture");
  btn.innerHTML = '<span class="pgx">⤢ Expand</span><img alt="" src="' + base + 'picture.jpg">';
  h1.after(btn);
  var box = null;
  function close() { if (box) { box.remove(); box = null; document.removeEventListener("keydown", onKey); btn.focus(); } }
  function onKey(e) { if (e.key === "Escape") close(); }
  btn.onclick = function () {
    box = document.createElement("div");
    box.className = "pgbox"; box.setAttribute("role", "dialog"); box.setAttribute("aria-label", "Picture");
    box.innerHTML = '<img alt="" src="' + base + 'picture_hd.png"><div class="pgbar"><a href="' + base + 'picture_hd.png" target="_blank" rel="noopener">Open full size</a><button type="button">Close</button></div>';
    box.onclick = function (e) { if (e.target === box || e.target.tagName === "BUTTON") close(); };
    document.body.appendChild(box);
    document.addEventListener("keydown", onKey);
    box.querySelector("button").focus();
  };
})();
