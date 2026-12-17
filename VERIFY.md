# Verify

Checked locally before committing:

- `python3 main.py /tmp/pillow1.png` and a second run to
  `/tmp/pillow2.png` produce byte-identical files.
- Output is a 1024x1024 PNG, 38,350 bytes (gate limit 1 MiB),
  sha256 `c5b829f11e9e9b09da61080d926a4bcf239cd50e6b4256d21d5972bc03dd4816`.
- Runtime is a few seconds per run, well inside the 60 s budget.
- The image was visually inspected: caption-free, no letters or
  numerals, frantic squashed clock under a blissfully sleeping
  orange cat.
