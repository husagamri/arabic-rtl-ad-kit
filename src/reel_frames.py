#!/usr/bin/env python3
"""Turn 1080x1350 carousel images into 1080x1920 (9:16) reel frames.

A 4:5 carousel image does not fill a 9:16 reel frame. The trick used
here is the same one behind most still-image reels: stretch the image
to fill the frame, blur it heavily and darken it slightly, then paste
the sharp original centred on top. The result looks like a deliberate
background instead of black bars.

Usage:
    python -m src.reel_frames --src output/ --out output/reel-frames/
    python -m src.reel_frames --src output/ --out output/reel-frames/ --blur 45 --brightness 0.75

Then assemble the frames into a video with ffmpeg, one frame per
segment, e.g.:
    ffmpeg -loop 1 -t 3 -i frame-01.jpg -loop 1 -t 3 -i frame-02.jpg \
        -filter_complex "[0:v][1:v]concat=n=2:v=1" reel.mp4
"""
import argparse
import os
import sys

from PIL import Image, ImageEnhance, ImageFilter

SRC_SIZE = (1080, 1350)
FRAME_SIZE = (1080, 1920)


def make_frame(image, blur=45, brightness=0.75):
    """Return a 1080x1920 frame with *image* centred on its blurred self."""
    if image.size != SRC_SIZE:
        raise ValueError(
            f"Expected a {SRC_SIZE[0]}x{SRC_SIZE[1]} image, "
            f"got {image.size[0]}x{image.size[1]}")
    bg = image.resize(FRAME_SIZE, Image.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(blur))
    bg = ImageEnhance.Brightness(bg).enhance(brightness)
    bg.paste(image, (0, (FRAME_SIZE[1] - SRC_SIZE[1]) // 2))
    return bg


def convert_dir(src_dir, out_dir, blur=45, brightness=0.75):
    os.makedirs(out_dir, exist_ok=True)
    made = 0
    for name in sorted(os.listdir(src_dir)):
        if not name.lower().endswith((".png", ".jpg", ".jpeg")):
            continue
        src = os.path.join(src_dir, name)
        dst = os.path.join(out_dir, os.path.splitext(name)[0] + "-1920.jpg")
        if os.path.exists(dst):
            print(f"exists {dst}")
            continue
        frame = make_frame(Image.open(src).convert("RGB"),
                           blur=blur, brightness=brightness)
        frame.save(dst, quality=92)
        print(f"made {dst}")
        made += 1
    print(f"done: {made} new frames in {out_dir}")
    return made


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Convert 1080x1350 carousel images to 1080x1920 frames.")
    parser.add_argument("--src", required=True,
                        help="Directory of 1080x1350 PNG/JPG slides")
    parser.add_argument("--out", required=True,
                        help="Output directory for the 1080x1920 frames")
    parser.add_argument("--blur", type=int, default=45,
                        help="Background blur radius (default: 45)")
    parser.add_argument("--brightness", type=float, default=0.75,
                        help="Background brightness factor (default: 0.75)")
    args = parser.parse_args(argv)
    convert_dir(args.src, args.out, blur=args.blur,
                brightness=args.brightness)
    return 0


if __name__ == "__main__":
    sys.exit(main())
