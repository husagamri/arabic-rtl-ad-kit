# Arabic RTL Ad Kit

A small toolkit for building Arabic right-to-left Instagram carousels
and short video reels for a small brand — with Pillow, rembg and a QR
helper. No design tool, no subscription: a JSON config in, finished
1080×1350 slides out.

## What it does

- **`src/carousel.py`** — builds a 1080×1350 (4:5) Instagram carousel
  from a JSON config. The core is an RTL text helper: Arabic words are
  shaped and laid out right-to-left (via Pillow + raqm) while Latin
  words such as brand names stay left-to-right in the same line, with
  word wrapping. Slide types: hero, benefit, packshot, tagline, CTA.
  It can also draw a strip of small QR codes at the bottom of a slide.
- **`src/cutout.py`** — removes the background from a product photo
  with rembg and trims it to a clean transparent PNG, ready to paste
  onto a slide. Defaults to the light `u2net` model, which runs on
  small machines where the default large model runs out of memory.
- **`src/reel_frames.py`** — turns 1080×1350 carousel images into
  1080×1920 (9:16) reel frames: the image is stretched, blurred and
  darkened as a background, with the sharp original centred on top.

## Who it is for

Small brands and creators who post in Arabic and need consistent,
readable product graphics without a designer for every post. You bring
your own photos, fonts, colours and copy in the config; the scripts do
the layout.

## Status

Built and used in production for a small skincare brand: 50 carousel
images and 10 Reels were produced with the scripts this kit is cleaned
up from. This is a small, honest toolkit — not a framework, and not a
design system. No download, star or user numbers are claimed here,
because there are none to claim yet.

## Quickstart

```bash
pip install -r requirements.txt
```

Fonts are **not** bundled. Supply your own Arabic fonts — free options
that work with raqm: Alexandria, Tajawal, Noto Naskh Arabic (all on
Google Fonts). Pillow must be built with raqm support, or Arabic
letters will not join:

```bash
python -c "from PIL import features; print(features.check('raqm'))"
```

Then follow `examples/README.md`:

```bash
# 1. Cut out your product photo (transparent PNG)
python -m src.cutout assets/product-photo.jpg assets/product-cutout.png --width 600

# 2. Build the example slides into output/
python -m src.carousel --config examples/example-config.json --out output/

# 3. Turn the slides into 1080x1920 reel frames
python -m src.reel_frames --src output/ --out output/reel-frames/
```

Edit `examples/example-config.json` to change colours, fonts, copy,
photos and QR links — everything brand-specific lives there, not in
the code. Assemble the reel frames into a video with ffmpeg; see the
docstring in `src/reel_frames.py`.

## Requirements

- Python 3.10+
- Pillow with raqm support, numpy — see `requirements.txt`
- `rembg` — only for `src/cutout.py`
- `qrcode[pil]` — only for the QR strip in `src/carousel.py`

## License

MIT — see `LICENSE`.
