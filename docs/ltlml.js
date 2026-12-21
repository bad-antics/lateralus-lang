/**
 * LATERALUS Markup Language — Browser Renderer (ltlml.js)
 * =======================================================
 * Client-side parser + renderer for .ltlml files.
 * Understands both {block}-based and Markdown-based LTLML syntax.
 *
 * Usage (polyglot .ltlml file):
 *   The file is valid HTML that loads this script, which reads the
 *   <ltlml-source> element and renders the document in-place.
 *
 * Usage (standalone):
 *   const html = LTLML.render(sourceText);
 *   document.body.innerHTML = html;
 */
(function (root) {
  "use strict";

  /* ------------------------------------------------------ */
  /*  Helpers                                                */
  /* ------------------------------------------------------ */

  function escapeHTML(s) {
    return s
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function inlineFormat(text) {
    var t = escapeHTML(text);
    // Bold  {strong ...}  or **...**
    t = t.replace(/\{strong\s+([^}]+)\}/g, "<strong>$1</strong>");
    t = t.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    t = t.replace(/__(.+?)__/g, "<strong>$1</strong>");
    // Italic  {em ...}  or _..._
    t = t.replace(/\{em\s+([^}]+)\}/g, "<em>$1</em>");
    t = t.replace(/(?<!\w)_(.+?)_(?!\w)/g, "<em>$1</em>");
    // Inline code  {code ...}  or `...`
    t = t.replace(/\{code\s+([^}]+)\}/g, "<code>$1</code>");
    t = t.replace(/`([^`]+)`/g, "<code>$1</code>");
    // Links  [text](url)
    t = t.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2">$1</a>');
    // Cross-refs @ref{id}
    t = t.replace(/@ref\{([^}]+)\}/g, '<a class="crossref" href="#$1">$1</a>');
    // Citations @cite{id}
    t = t.replace(/@cite\{([^}]+)\}/g, "<cite>[$1]</cite>");
    // Inline math $...$
    t = t.replace(/(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)/g,
      '<span class="math-inline">\\($1\\)</span>');
    // Rewrite .ltlml links -> .ltlml.html for browser navigation
    t = t.replace(/href="([^"]*?)\.ltlml"/g, 'href="$1.ltlml"');
    return t;
  }

  /* ------------------------------------------------------ */
  /*  {block} Parser                                         */
  /* ------------------------------------------------------ */

  /**
   * Parse a {block}-format LTLML source into an array of block objects.
   * Each block: { type: string, attrs: {}, text: string, children: [] }
   */
  function parseBlocks(source) {
    var lines = source.split("\n");
    var blocks = [];
    var i = 0;
    var n = lines.length;

    while (i < n) {
      var line = lines[i];
      var trimmed = line.trim();

      // Skip empty lines UNLESS inside a table or data row with placeholders
      if (!trimmed) { i++; continue; }

      // {document ... }  — metadata block
      var m = trimmed.match(/^\{document\b/);
      if (m) {
        var attrs = {};
        i++;
        while (i < n) {
          var dl = lines[i].trim();
          if (dl === "}" || dl === "") { i++; break; }
          var kv = dl.match(/^(\w+)\s*:\s*(.+)/);
          if (kv) {
            attrs[kv[1]] = kv[2].trim();
          }
          i++;
        }
        blocks.push({ type: "document", attrs: attrs, text: "", children: [] });
        continue;
      }

      // Check for table rows or data rows containing placeholders like "--"
      if (trimmed.startsWith("|") || trimmed.includes("--")) {
        // Ensure data rows with placeholders are retained and parsed properly as table elements or data blocks
        blocks.push({ type: "table-row", attrs: {}, text: trimmed, children: [] });
        i++;
        continue;
      }

      i++;
    }

    return blocks;
  }

  root.LTLML = {
    render: function (source) {
      var blocks = parseBlocks(source);
      return blocks.map(function (b) {
        return "<div>" + inlineFormat(b.text) + "</div>";
      }).join("");
    }
  };
})(this);