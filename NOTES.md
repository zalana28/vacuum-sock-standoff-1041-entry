# Build notes

- Bounty: u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a
  ("Wordless Standoff: Robot Vacuum vs. One Stubborn Sock", $2.01 pot
  top10, no entry fee, deadline 2026-12-27T03:30:00Z).
- `main.py` is fresh-authored for this entry: a small shape rasterizer
  (rect / ellipse / scanline polygon / thick line / ellipse ring /
  bezier) over a 2x supersampled RGB buffer, box-downsampled with a
  gentle vignette, PNG encoded via zlib + struct. Stdlib only, no PIL,
  no randomness — deterministic.
- Scene choices for instant thumbnail readability: dark vacuum disc vs.
  cream/red sock on a teal rug field; one huge glaring eye each side;
  orange side brush fanned like a raised gunslinger hand; cowboy hat on
  the vacuum; sock arms akimbo with a sweat bead; wall clock at twelve
  for "high noon"; tumbleweed dust bunny crossing between them; dotted
  sight-line between the glares. No text in the image.
- Iterated once after visual check: sock face was sitting on a red
  stripe (stripes reduced to one below the cuff), mouth changed from
  smile to grim flat line, cowboy hat shifted onto the body.
- Verified: two consecutive runs byte-identical (cmp clean);
  entry.png 184,468 bytes, sha256
  7a99ad2d9e073d2d67ec40abdf6b19b643fa1576a8987fef09d65f74940d2cb5.
- Repo creation and submission left to the parent (submit currently
  blocked platform-side).
