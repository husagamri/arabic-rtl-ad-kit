#!/usr/bin/env python3
"""Remove the background from a product photo and trim it to a clean cutout.

Uses rembg to cut the product out of its studio photo, trims the
transparent border, and optionally resizes to a target width. The result
is a transparent PNG you can paste onto any ad background.

Model note (learned the hard way): rembg's default model is large
(~1 GB) and can be killed for lack of memory on small machines. The
``u2net`` model (~170 MB) is much lighter and works well for product
photos on a plain background, so it is the default here. Pass
``--model`` to try another one.

Usage:
    python -m src.cutout photo.jpg cutout.png
    python -m src.cutout photo.jpg cutout.png --width 600
    python -m src.cutout photo.jpg cutout.png --model u2net --no-trim
"""
import argparse
import os
import sys


def cutout(input_path, output_path, width=None, model="u2net", trim=True):
    """Cut the product out of *input_path* and save it to *output_path*.

    Returns the output path.
    """
    try:
        from rembg import new_session, remove
    except ImportError as exc:
        raise SystemExit(
            "rembg is not installed. Install it first:\n"
            "    pip install -r requirements.txt\n"
            f"({exc})"
        ) from exc
    from PIL import Image
    import numpy as np

    session = new_session(model)
    src = Image.open(input_path).convert("RGBA")
    cut = remove(src, session=session)
    if trim:
        alpha = np.asarray(cut)[:, :, 3]
        ys, xs = np.where(alpha > 10)
        if len(xs) == 0 or len(ys) == 0:
            raise SystemExit(f"No opaque subject found in {input_path!r}.")
        cut = cut.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    if width is not None and cut.width != width:
        height = int(round(cut.height * width / cut.width))
        cut = cut.resize((width, height), Image.LANCZOS)
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    cut.save(output_path)
    return output_path


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Remove the background from a product photo."
    )
    parser.add_argument("input", help="Product photo, e.g. products/jar.jpg")
    parser.add_argument("output", help="Where to save the PNG cutout")
    parser.add_argument("--width", type=int, default=None,
                        help="Resize the cutout to this width (px)")
    parser.add_argument("--model", default="u2net",
                        help="rembg model to use (default: u2net)")
    parser.add_argument("--no-trim", action="store_true",
                        help="Keep the full frame instead of trimming "
                             "the transparent border")
    args = parser.parse_args(argv)
    out = cutout(args.input, args.output, width=args.width,
                 model=args.model, trim=not args.no_trim)
    print(f"saved {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
