"""A4 vector typesetting with explicit page and table bounds."""

from io import BytesIO
from textwrap import wrap

import font_roboto
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

W, H = A4
L = 38
WIDTH = W - 2 * L
NAVY = "#10253B"
TEAL = "#006D65"
MINT = "#DFF4F0"
LIGHT = "#F1F5F8"
INK = "#223D50"
MUTED = "#486074"
RED = "#A33132"
WHITE = "#FFFFFF"
for name, face in [
    ("R", font_roboto.Roboto),
    ("B", font_roboto.RobotoBold),
    ("H", font_roboto.RobotoBlack),
]:
    pdfmetrics.registerFont(TTFont(name, face))


class Book:
    def __init__(self, digest, title):
        self.buffer = BytesIO()
        self.c = Canvas(self.buffer, pagesize=A4, invariant=True, pageCompression=True)
        self.c.setAuthor("Zippto Night Owl | India AI")
        self.c.setTitle(title)
        self.digest = digest
        self.number = 0
        self.y = 0

    def box(self, x, y, w, h, color, r=0):
        self.c.setFillColor(HexColor(color))
        self.c.roundRect(x, H - y - h, w, h, r, stroke=0, fill=1)

    def text(self, x, y, s, size=11, font="R", color=INK, right=False):
        s = str(s)
        width = pdfmetrics.stringWidth(s, font, size)
        if right:
            x -= width
        if x < 8 or x + width > W - 8 or y > H - 8:
            raise ValueError((self.number, x, y, s))
        self.c.setFont(font, size)
        self.c.setFillColor(HexColor(color))
        self.c.drawString(x, H - y, s)

    def paragraph(self, s, size=11, width=WIDTH, x=L, color=INK, font="R", gap=11):
        line = ""
        for word in str(s).split():
            new = (line + " " + word).strip()
            if pdfmetrics.stringWidth(new, font, size) > width:
                self.text(x, self.y, line, size, font, color)
                self.y += size * 1.36
                line = word
            else:
                line = new
        self.text(x, self.y, line, size, font, color)
        self.y += size * 1.36 + gap

    def close(self):
        if self.y > 800:
            raise ValueError(f"Overflow on page {self.number} at {self.y}")
        self.box(L, 795, WIDTH, 1, "#C9D7DC")
        self.text(
            L, 815, f"ZIPPTO   /   NIGHT OWL      •      v1.1    /    {self.digest}", 8, "B", MUTED
        )
        self.text(W - L, 815, f"INDIA AI     /     {self.number:02d}", 8, "B", MUTED, True)
        self.c.showPage()

    def page(self, section, title, subtitle):
        if self.number:
            self.close()
        self.number += 1
        self.c.bookmarkPage(f"p{self.number}")
        self.c.addOutlineEntry(title, f"p{self.number}")
        self.box(0, 0, W, 52, NAVY)
        self.box(L, 21, 9, 9, "#36D4B6", 2)
        self.text(L + 17, 30, "ZIPPTO    /    NIGHT OWL", 10, "H", WHITE)
        self.text(W - L, 30, section.upper(), 9, "B", "#80E6D2", True)
        self.text(L, 92, title, 24, "H", NAVY)
        self.y = 116
        self.paragraph(subtitle, 11, color=MUTED, gap=15)

    def heading(self, label):
        self.y += 6
        self.text(L, self.y, label, 13, "B", TEAL)
        self.y += 21

    def table(self, heads, rows, widths=None, size=10, h=23, left=(0,)):
        widths = widths or [1] * len(heads)
        widths = [WIDTH * v / sum(widths) for v in widths]
        top = self.y - 10
        for i, row in enumerate([heads, *rows]):
            self.box(L, top, WIDTH, h, NAVY if i == 0 else (LIGHT if i % 2 else "#F9FBFC"))
            x = L
            for j, (w, value) in enumerate(zip(widths, row, strict=True)):
                font = "B" if i == 0 or j == 0 else "R"
                color = WHITE if not i else RED if str(value).startswith("−") else INK
                s = str(value)
                fs = min(size, (w - 10) / max(pdfmetrics.stringWidth(s, font, 1), 0.001))
                if fs < 7.6:
                    raise ValueError((self.number, s, w, fs))
                self.text(
                    x + 6 if j in left else x + w - 6,
                    top + h * 0.5 + fs * 0.34,
                    s,
                    fs,
                    font,
                    color,
                    j not in left,
                )
                x += w
            top += h
        self.y = top + 22

    def link(self, label, url):
        self.text(L, self.y, label, 10, "B", TEAL)
        self.c.linkURL(url, (L, H - self.y - 4, W - L, H - self.y + 11), relative=0, thickness=0)
        self.y += 18

    def sql(self, s):
        lines = [
            line
            for raw in s.splitlines()
            for line in wrap(
                raw,
                width=92,
                replace_whitespace=False,
                drop_whitespace=True,
                break_long_words=False,
                break_on_hyphens=False,
            )
        ]
        self.box(L, self.y - 11, WIDTH, 13 + 11 * len(lines), LIGHT, 4)
        for line in lines:
            self.text(L + 8, self.y + 2, line, 8.9, "Courier", NAVY)
            self.y += 11
        self.y += 22

    def finish(self):
        self.close()
        self.c.save()
        return self.buffer.getvalue()
