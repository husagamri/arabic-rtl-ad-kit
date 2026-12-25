# Examples

`example-config.json` is a complete, working config for the carousel
builder. It uses placeholder copy ("Example Brand") and placeholder
asset paths — **no real product photos, logos or links are included
in this repo**. Supply your own:

## Assets you need to provide

| Path in the config | What to put there |
|---|---|
| `fonts/Headline.ttf` | A bold Arabic font, e.g. Alexandria (Google Fonts) |
| `fonts/Body.ttf` | A regular Arabic font, e.g. Tajawal or Noto Naskh Arabic |
| `fonts/Latin.ttf` | A Latin font, e.g. Inter |
| `assets/logo.png` | Your logo, transparent PNG (optional — omit the key if you have none) |
| `assets/hero-photo.jpg` | A photo for the hero slide (any 4:5-ish photo works) |
| `assets/product-cutout.png` | A transparent product cutout — make one with `src/cutout.py` |

Free fonts that work with raqm: Alexandria, Tajawal, Noto Naskh
Arabic, Noto Kufi Arabic — all on Google Fonts. Pillow must be built
with raqm support, or Arabic letters will not join. Check with:

```bash
python -c "from PIL import features; print(features.check('raqm'))"
```

## Run it

```bash
pip install -r requirements.txt

# 1. Cut out your product photo (transparent PNG)
python -m src.cutout assets/product-photo.jpg assets/product-cutout.png --width 600

# 2. Build the 5 example slides into output/
python -m src.carousel --config examples/example-config.json --out output/

# 3. Turn the slides into 1080x1920 reel frames
python -m src.reel_frames --src output/ --out output/reel-frames/
```

Then assemble the frames into a video with ffmpeg (see the
docstring in `src/reel_frames.py`).

## QR links

The `qr_links` in the example config point at `example.com` on
purpose. Replace them with your own Instagram / Facebook / WhatsApp
links. The QR codes are generated natively at a small module size and
are never downscaled, so they stay scannable at small sizes.
