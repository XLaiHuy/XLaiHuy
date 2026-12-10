from pathlib import Path
from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SCENES_DIR = ROOT / "assets" / "scenes"
BRAIN_DIR = Path(r"C:\Users\HUY\.gemini\antigravity\brain\1bdaa223-5c13-4dc0-a4f8-d70e32c1396f")

SCENES = [
    ("saigon-morning.jpg", BRAIN_DIR / "concept_ailab_morning_1796909075195.jpg", (960, 490), (0.5, 0.5)),
    ("saigon-sunset.jpg", BRAIN_DIR / "concept_ailab_sunset_1796909078905.jpg", (960, 490), (0.5, 0.5)),
    ("saigon-night.jpg", BRAIN_DIR / "concept_ailab_night_rain_1796909084749.jpg", (960, 490), (0.5, 0.5)),
    ("saigon-night-clear.jpg", BRAIN_DIR / "concept_ailab_night_clear_1796909090285.jpg", (960, 490), (0.5, 0.5)),
    ("rooftop-court.jpg", BRAIN_DIR / "concept_court_arena_final_1796828184890.jpg", (960, 456), (0.5, 0.52)),
    ("saigon-cafe.jpg", BRAIN_DIR / "concept_saigon_cafe_1796871302056.jpg", (960, 400), (0.5, 0.56)),
]


def main() -> None:
    SCENES_DIR.mkdir(parents=True, exist_ok=True)
    for stale_png in SCENES_DIR.glob("*.png"):
        stale_png.unlink()
        print(f"[removed stale] {stale_png.name}")
    for out_name, src_path, size, centering in SCENES:
        assert src_path.exists(), f"Missing concept image: {src_path}"
        with Image.open(src_path) as raw:
            im = raw.convert("RGB")
            hd = ImageOps.fit(im, size, method=Image.Resampling.LANCZOS, centering=centering)
            hd = hd.filter(ImageFilter.UnsharpMask(radius=0.8, percent=85, threshold=2))
            out_path = SCENES_DIR / out_name
            hd.save(out_path, format="JPEG", quality=86, subsampling=0, optimize=True)
            print(f"[scene] {out_name}: {hd.size}, {out_path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
