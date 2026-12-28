"""Markdown tables, read as cells.

The skill's numbers live in markdown tables, so the preview reads tables rather
than keeping a second copy of the numbers.
"""


def cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def tables(text):
    """Every markdown table in a document, each a list of rows of cells."""
    found, block = [], []
    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            block.append(cells(line))
        elif block:
            found.append(block)
            block = []
    if block:
        found.append(block)
    return found


def is_divider(row):
    return all(set(cell) <= set("-: ") and cell for cell in row)


def mode_columns(header, modes):
    """The index of each mode's column, from a header that names the modes."""
    index = {}
    for position, cell in enumerate(header):
        low = cell.lower()
        for mode in modes:
            if mode in low and mode not in index:
                index[mode] = position
    return index if len(index) == 3 else {}
