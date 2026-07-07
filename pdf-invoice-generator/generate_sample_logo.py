"""
generate_sample_logo.py

Makes a simple placeholder logo (a colored badge with initials) so the
project has something to render out of the box.

Not meant to be an actual company logo - it just gives
invoice_generator.py an image to demonstrate logo placement. Replace
assets/logo.png with a real PNG (transparent background works best)
before using this for an actual client or business.
"""

from PIL import Image, ImageDraw, ImageFont

COMPANY_INITIALS = "BW"
BADGE_COLOR = (26, 63, 92)     # dark navy
TEXT_COLOR = (255, 255, 255)


def main():
    size = (300, 300)
    img = Image.new("RGBA", size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)

    # rounded-square badge
    draw.rounded_rectangle([10, 10, 290, 290], radius=40, fill=BADGE_COLOR)

    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 120)
    except OSError:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), COMPANY_INITIALS, font=font)
    text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(
        ((size[0] - text_w) / 2 - bbox[0], (size[1] - text_h) / 2 - bbox[1]),
        COMPANY_INITIALS, font=font, fill=TEXT_COLOR
    )

    img.save("assets/logo.png")
    print("Saved placeholder logo to assets/logo.png (swap this for a real logo)")


if __name__ == "__main__":
    main()
