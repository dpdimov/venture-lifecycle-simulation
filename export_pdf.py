#!/usr/bin/env python3
"""Export REPORT.md to formatted PDF using fpdf2."""
from fpdf import FPDF
from pathlib import Path
import re

report_md = Path(__file__).parent / "REPORT.md"
output_pdf = Path(__file__).parent / "REPORT.pdf"

md_text = report_md.read_text()


def sanitize(text):
    """Replace unicode chars that Helvetica can't render."""
    replacements = {
        "\u2014": "--",   # em dash
        "\u2013": "-",    # en dash
        "\u2018": "'",    # left single quote
        "\u2019": "'",    # right single quote
        "\u201c": '"',    # left double quote
        "\u201d": '"',    # right double quote
        "\u2022": "-",    # bullet
        "\u2026": "...",  # ellipsis
        "\u2192": "->",   # right arrow
        "\u2190": "<-",   # left arrow
        "\u2248": "~",    # approx
        "\u2265": ">=",   # >=
        "\u2264": "<=",   # <=
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    # Catch any remaining non-latin-1 characters
    text = text.encode("latin-1", errors="replace").decode("latin-1")
    return text


def clean_md(text):
    """Strip markdown formatting markers."""
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    text = re.sub(r'`(.+?)`', r'\1', text)
    return sanitize(text)


class ReportPDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Helvetica", "I", 8)
            self.set_text_color(128, 128, 128)
            self.cell(0, 10, "Venture Simulation Report", align="C")
            self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")


pdf = ReportPDF()
pdf.alias_nb_pages()
pdf.set_auto_page_break(auto=True, margin=20)
pdf.add_page()

lines = md_text.split("\n")
i = 0
in_table = False
table_rows = []


def render_table(pdf, rows):
    if not rows or len(rows) < 2:
        return
    parsed = []
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        parsed.append(cells)
    header = parsed[0]
    data = [r for r in parsed[2:] if r]
    num_cols = len(header)
    if num_cols == 0:
        return
    effective_width = pdf.w - pdf.l_margin - pdf.r_margin
    col_width = effective_width / num_cols

    pdf.set_font("Helvetica", "B", 8)
    pdf.set_fill_color(236, 240, 241)
    for cell in header:
        pdf.cell(col_width, 6, clean_md(cell), border=1, fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 7.5)
    for row in data:
        cell_texts = []
        max_h = 5.5
        for j, cell in enumerate(row[:num_cols]):
            ct = clean_md(cell)
            cell_texts.append(ct)
            needed = max(1, int(len(ct) / (col_width / 2.0)))
            max_h = max(max_h, 5.5 * needed)
        max_h = min(max_h, 30)

        for j, text in enumerate(cell_texts):
            x = pdf.get_x()
            y = pdf.get_y()
            pdf.rect(x, y, col_width, max_h)
            pdf.set_xy(x + 0.5, y + 0.5)
            pdf.multi_cell(col_width - 1, 5, text)
            pdf.set_xy(x + col_width, y)
        pdf.set_y(pdf.get_y() + max_h)
    pdf.ln(4)


while i < len(lines):
    line = lines[i]

    # Table detection
    if "|" in line and not line.strip().startswith("```"):
        if not in_table:
            in_table = True
            table_rows = []
        table_rows.append(line)
        i += 1
        continue
    elif in_table:
        render_table(pdf, table_rows)
        in_table = False
        table_rows = []

    # H1
    if line.startswith("# ") and not line.startswith("##"):
        pdf.set_font("Helvetica", "B", 18)
        pdf.set_text_color(26, 26, 26)
        pdf.ln(6)
        pdf.multi_cell(0, 10, sanitize(line[2:].strip()))
        pdf.set_draw_color(51, 51, 51)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
        pdf.ln(4)
    # H3 (check before H2)
    elif line.startswith("### "):
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(52, 73, 94)
        pdf.ln(4)
        pdf.multi_cell(0, 6, sanitize(line[4:].strip()))
        pdf.ln(2)
    # H2
    elif line.startswith("## "):
        pdf.set_font("Helvetica", "B", 14)
        pdf.set_text_color(44, 62, 80)
        pdf.ln(6)
        pdf.multi_cell(0, 8, sanitize(line[3:].strip()))
        pdf.set_draw_color(189, 195, 199)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
        pdf.ln(3)
    # Horizontal rule
    elif line.strip() == "---":
        pdf.set_draw_color(200, 200, 200)
        pdf.ln(4)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
        pdf.ln(4)
    # Blockquote
    elif line.startswith("> "):
        text = line[2:].strip()
        while i + 1 < len(lines) and lines[i + 1].startswith("> "):
            i += 1
            text += " " + lines[i][2:].strip()
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(85, 85, 85)
        x = pdf.get_x()
        pdf.set_x(x + 8)
        y_start = pdf.get_y()
        pdf.multi_cell(pdf.w - pdf.l_margin - pdf.r_margin - 16, 5, clean_md(text))
        y_end = pdf.get_y()
        pdf.set_draw_color(127, 140, 141)
        pdf.set_line_width(0.5)
        pdf.line(x + 4, y_start, x + 4, y_end)
        pdf.set_line_width(0.2)
        pdf.ln(3)
        pdf.set_text_color(26, 26, 26)
    # Bullet point
    elif line.strip().startswith("- ") or line.strip().startswith("* "):
        text = line.strip()[2:]
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(26, 26, 26)
        indent = 8
        pdf.set_x(pdf.l_margin + indent)
        pdf.multi_cell(pdf.w - pdf.l_margin - pdf.r_margin - indent, 5.5,
                       "- " + clean_md(text))
        pdf.ln(1)
    # Numbered list
    elif re.match(r'^\d+\.', line.strip()):
        text = re.sub(r'^\d+\.\s*', '', line.strip())
        num = re.match(r'^(\d+)\.', line.strip()).group(1)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(26, 26, 26)
        indent = 8
        pdf.set_x(pdf.l_margin + indent)
        pdf.multi_cell(pdf.w - pdf.l_margin - pdf.r_margin - indent, 5.5,
                       f"{num}.  {clean_md(text)}")
        pdf.ln(1)
    # Empty line
    elif line.strip() == "":
        pdf.ln(3)
    # Normal paragraph
    else:
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(26, 26, 26)
        para = line.strip()
        while (i + 1 < len(lines) and lines[i + 1].strip()
               and not lines[i + 1].startswith("#")
               and not lines[i + 1].startswith("> ")
               and not lines[i + 1].strip().startswith("- ")
               and not lines[i + 1].strip().startswith("* ")
               and "|" not in lines[i + 1]
               and lines[i + 1].strip() != "---"
               and not re.match(r'^\d+\.', lines[i + 1].strip())):
            i += 1
            para += " " + lines[i].strip()
        pdf.multi_cell(0, 5.5, clean_md(para))
        pdf.ln(2)

    i += 1

if in_table:
    render_table(pdf, table_rows)

pdf.output(str(output_pdf))
print(f"PDF saved to {output_pdf}")
