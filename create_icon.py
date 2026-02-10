"""Generate the OHH Guard app icon programmatically."""
from PIL import Image, ImageDraw

def create_icon():
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    cx, cy = size // 2, size // 2

    # Shield shape
    shield = [
        (cx, 20),           # top center
        (cx + 100, 55),     # top right
        (cx + 90, 170),     # mid right
        (cx, 240),          # bottom point
        (cx - 90, 170),     # mid left
        (cx - 100, 55),     # top left
    ]
    # Dark outer shield
    d.polygon(shield, fill=(15, 15, 35, 255), outline=(231, 76, 60, 255))

    # Inner shield (slightly smaller)
    inner = [
        (cx, 35),
        (cx + 82, 62),
        (cx + 74, 160),
        (cx, 222),
        (cx - 74, 160),
        (cx - 82, 62),
    ]
    d.polygon(inner, fill=(22, 22, 50, 255))

    # Eye shape (almond)
    eye_cy = cy - 10
    eye_w, eye_h = 60, 28
    d.ellipse((cx - eye_w, eye_cy - eye_h, cx + eye_w, eye_cy + eye_h),
              fill=None, outline=(231, 76, 60, 255), width=4)

    # Iris
    d.ellipse((cx - 22, eye_cy - 22, cx + 22, eye_cy + 22),
              fill=(231, 76, 60, 255))

    # Pupil
    d.ellipse((cx - 10, eye_cy - 10, cx + 10, eye_cy + 10),
              fill=(15, 15, 35, 255))

    # Pupil highlight
    d.ellipse((cx - 4, eye_cy - 8, cx + 4, eye_cy - 2),
              fill=(255, 255, 255, 200))

    # Red alert line under the eye
    d.line((cx - 50, eye_cy + 50, cx + 50, eye_cy + 50),
           fill=(231, 76, 60, 200), width=4)
    d.line((cx - 35, eye_cy + 60, cx + 35, eye_cy + 60),
           fill=(231, 76, 60, 140), width=3)

    # Save as ICO (multiple sizes)
    img_256 = img.copy()
    img_64 = img.resize((64, 64), Image.LANCZOS)
    img_48 = img.resize((48, 48), Image.LANCZOS)
    img_32 = img.resize((32, 32), Image.LANCZOS)
    img_16 = img.resize((16, 16), Image.LANCZOS)

    img_256.save("icon.ico", format="ICO",
                 sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (256, 256)],
                 append_images=[img_64, img_48, img_32, img_16])
    print("[+] icon.ico created")

if __name__ == "__main__":
    create_icon()
