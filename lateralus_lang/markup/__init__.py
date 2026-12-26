# -*- coding: utf-8 -*-
"""
Lateralus Markup Parser and Renderer.
Handles parsing and rendering of .ltlml files, including Markdown, blocks, and tables.
"""

import re
from typing import List, Dict, Any, Optional

def render_ltlml(source: str) -> str:
    """Render LTLML source into HTML."""
    lines = source.splitlines()
    html_parts = []
    
    in_table = False
    table_headers = []
    table_rows = []

    def flush_table():
        nonlocal in_table, table_headers, table_rows
        if not in_table:
            return
        
        table_html = ['<table>']
        if table_headers:
            table_html.append('<thead><tr>')
            for h in table_headers:
                table_html.append(f'<th>{h.strip()}</th>')
            table_html.append('</tr></thead>')
        
        table_html.append('<tbody>')
        for row in table_rows:
            table_html.append('<tr>')
            for cell in row:
                table_html.append(f'<td>{cell.strip()}</td>')
            table_html.append('</tr>')
        table_html.append('</tbody></table>')
        
        html_parts.append(''.join(table_html))
        in_table = False
        table_headers = []
        table_rows = []

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Table detection
        if stripped.startswith('|') and stripped.endswith('|'):
            # Parse table row
            # Fix for #2948: strip exactly one leading/trailing pipe to preserve empty cells
            row_content = line.strip()
            if row_content.startswith('|'):
                row_content = row_content[1:]
            if row_content.endswith('|'):
                row_content = row_content[:-1]
            
            cells = row_content.split('|')
            
            # Check if separator row (|---|---|...)
            if all(re.match(r'^\s*[-:]+[-| :]*$', c) for c in cells):
                i += 1
                continue
            
            if not in_table:
                in_table = True
                table_headers = cells
            else:
                table_rows.append(cells)
            i += 1
            continue
        else:
            flush_table()

        # Regular paragraphs / headers / other elements
        if stripped.startswith('# '):
            html_parts.append(f'<h1>{stripped[2:].strip()}</h1>')
        elif stripped.startswith('## '):
            html_parts.append(f'<h2>{stripped[3:].strip()}</h2>')
        elif stripped.startswith('### '):
            html_parts.append(f'<h3>{stripped[4:].strip()}</h3>')
        elif stripped:
            html_parts.append(f'<p>{stripped}</p>')
        
        i += 1

    flush_table()
    return ''.join(html_parts)