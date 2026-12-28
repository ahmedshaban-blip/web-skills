"""The motion preview: a spec in, one self-contained HTML page out.

The pieces are small on purpose:

  paths          where the skill's own files are
  errors         SpecError
  md_tables      markdown tables, read as cells
  skill_tables   SKILL.md's mode table and references/motion.md's decision table
  cell           one cell of that table, read as numbers
  catalogue      a row plus a mode in, the numbers and the shape out
  fields         validation primitives, every problem naming its field
  blocks         the page's blocks and their ids
  tokens         the project's colours, type, radii and viewport
  load           the spec file
  spec_groups    the groups a spec declares, or the ones it implies
  spec_motion    easings, the spec's overrides, one mode's numbers
  spec_proposal  one proposal, resolved in all three modes
  spec           validate a whole spec, resolve every mode
  rows           the numbers printed under a frame
  css_snippet    the CSS block under a card, longhand only
  selection      the plain text the summary copies
  render_blocks  the mini page each card draws
  payload        the spec flattened for the page's script
  render_page    groups, cards and the summary
  cli            check, build and rows
"""
from . import catalogue, selection
from .cli import build, check, main
from .errors import SpecError
from .load import load as load_spec
from .paths import EXIT_BAD_SPEC
from .render_page import render
from .spec import normalize

__all__ = [
    "EXIT_BAD_SPEC", "SpecError", "build", "catalogue", "check", "load_spec", "main",
    "normalize", "render", "selection",
]
