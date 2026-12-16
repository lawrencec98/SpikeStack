import bisect
import re
import shutil
import zipfile
from pathlib import Path
from PIL import Image

# ==========================================
# CONFIGURATION
# ==========================================
FRED_ROOT = Path("./FRED")          # Folder containing train/ and test/ with .zip files
OUTPUT_DIR = Path("./fred_yolo")    # Output directory for Ultralytics YOLO format

MODALITY = "event"                           # Options: "rgb" or "event"
SINGLE_CLASS = True                       # True = all drones mapped to class 0 ("drone")
                                           # False = keep drone model names (e.g., "Betafpv air75")
USE_RGB_UNPADDED_BOXES = True              # True = uses coordinates_rgb.txt (for unpadded RGB)
                                           # False = uses coordinates.txt (for Event or padded RGB)
FRAME_STRIDE = 1                           # Set > 1 (e.g., 5) to subsample frames and save disk space
# ==========================================


def parse_fred_annotations(txt_path: Path):
    """
    Parses FRED annotation lines formatted as:
    time_in_seconds: x1, y1, x2, y2, id, class_name
    Returns (sorted_times_sec, float_dict)
    """
    float_dict = {}
    if not txt_path.exists():
        return [], float_dict

    with open(txt_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or ":" not in line:
                continue
            time_part, box_part = line.split(":", 1)
            parts = [p.strip() for p in box_part.split(",")]
            if len(parts) < 6:
                continue

            ts_sec = float(time_part.strip())
            x1, y1, x2, y2 = map(float, parts[:4])
            raw_cls = parts[5]
            float_dict.setdefault(ts_sec, []).append((x1, y1, x2, y2, raw_cls))

    return sorted(float_dict.keys()), float_dict


def extract_timestamp_seconds(filename_stem: str) -> float:
    """
    Converts FRED microsecond filename suffix (e.g. 'Video_1_frame_41632917')
    into seconds (41.632917) to match coordinates.txt.
    """
    match = re.search(r"(\d+\.\d+|\d+)$", filename_stem)
    if not match:
        return -1.0
    val = float(match.group(1))
    # FRED frame filenames store integer microseconds (e.g., 5099949 -> 5.099949s)
    return val / 1_000_000.0 if "." not in match.group(1) and val > 10000 else val


def find_modality_frames(seq_dir: Path, modality: str):
    """Finds RGB or Event frames and sorts them numerically by timestamp."""
    image_exts = {".jpg", ".jpeg", ".png"}
    all_imgs = [
        p for p in seq_dir.rglob("*")
        if p.suffix.lower() in image_exts and "__MACOSX" not in p.parts
    ]

    if modality == "rgb":
        matched = [p for p in all_imgs if any("rgb" in part.lower() for part in p.parts)]
    else:
        matched = [
            p for p in all_imgs
            if any("event" in part.lower() or "ev" in part.lower() for part in p.parts)
        ]

    selected = matched if matched else all_imgs
    return sorted(selected, key=lambda p: extract_timestamp_seconds(p.stem))


def lookup_boxes(ts_sec: float, sorted_times: list, float_dict: dict, tolerance: float = 0.017):
    """Finds annotations within half a 30fps frame (~17ms) of the frame timestamp."""
    if not sorted_times or ts_sec < 0:
        return []

    pos = bisect.bisect_left(sorted_times, ts_sec)
    candidates = []
    if pos < len(sorted_times):
        candidates.append(sorted_times[pos])
    if pos > 0:
        candidates.append(sorted_times[pos - 1])

    nearest = min(candidates, key=lambda c: abs(c - ts_sec))
    if abs(nearest - ts_sec) <= tolerance:
        return float_dict[nearest]
    return []


def convert_split(fred_split_dir: Path, yolo_split_name: str, class_map: dict):
    if not fred_split_dir.exists():
        print(f"[Skip] {fred_split_dir} does not exist.")
        return

    out_img_dir = OUTPUT_DIR / "images" / yolo_split_name
    out_lbl_dir = OUTPUT_DIR / "labels" / yolo_split_name
    out_img_dir.mkdir(parents=True, exist_ok=True)
    out_lbl_dir.mkdir(parents=True, exist_ok=True)

    temp_extract_root = OUTPUT_DIR / "_tmp_extract"
    temp_extract_root.mkdir(parents=True, exist_ok=True)

    zip_files = sorted(fred_split_dir.glob("*.zip"), key=lambda p: int(p.stem) if p.stem.isdigit() else p.stem)
    print(f"Processing {len(zip_files)} sequences in '{fred_split_dir.name}' -> '{yolo_split_name}'...")

    total_frames = 0
    labeled_frames = 0

    for zip_path in zip_files:
        seq_id = zip_path.stem
        seq_extract_dir = temp_extract_root / seq_id

        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(seq_extract_dir)

        ann_filename = "coordinates_rgb.txt" if (MODALITY == "rgb" and USE_RGB_UNPADDED_BOXES) else "coordinates.txt"
        ann_candidates = list(seq_extract_dir.rglob(ann_filename))
        if not ann_candidates:
            ann_candidates = list(seq_extract_dir.rglob("coordinates.txt"))

        sorted_times, float_dict = (
            parse_fred_annotations(ann_candidates[0]) if ann_candidates else ([], {})
        )

        frames = find_modality_frames(seq_extract_dir, MODALITY)
        if not frames:
            print(f"  [Warning] No {MODALITY} frames found in {zip_path.name}")
            shutil.rmtree(seq_extract_dir, ignore_errors=True)
            continue

        for idx, frame_path in enumerate(frames):
            if idx % FRAME_STRIDE != 0:
                continue

            ts_sec = extract_timestamp_seconds(frame_path.stem)
            boxes = lookup_boxes(ts_sec, sorted_times, float_dict)

            with Image.open(frame_path) as im:
                img_w, img_h = im.size

            out_stem = f"seq{seq_id}_{frame_path.stem}"
            dest_img_path = out_img_dir / f"{out_stem}{frame_path.suffix.lower()}"
            dest_lbl_path = out_lbl_dir / f"{out_stem}.txt"

            shutil.copy2(frame_path, dest_img_path)

            yolo_lines = []
            for (x1, y1, x2, y2, raw_cls) in boxes:
                x1 = max(0.0, min(x1, float(img_w)))
                y1 = max(0.0, min(y1, float(img_h)))
                x2 = max(0.0, min(x2, float(img_w)))
                y2 = max(0.0, min(y2, float(img_h)))

                bw = x2 - x1
                bh = y2 - y1
                if bw <= 1.0 or bh <= 1.0:
                    continue

                xc = ((x1 + x2) / 2.0) / img_w
                yc = ((y1 + y2) / 2.0) / img_h
                wn = bw / img_w
                hn = bh / img_h

                if SINGLE_CLASS:
                    cls_id = 0
                else:
                    if raw_cls not in class_map:
                        class_map[raw_cls] = len(class_map)
                    cls_id = class_map[raw_cls]

                yolo_lines.append(f"{cls_id} {xc:.6f} {yc:.6f} {wn:.6f} {hn:.6f}")

            with open(dest_lbl_path, "w", encoding="utf-8") as lf:
                lf.write("\n".join(yolo_lines))

            total_frames += 1
            if yolo_lines:
                labeled_frames += 1

        shutil.rmtree(seq_extract_dir, ignore_errors=True)

    shutil.rmtree(temp_extract_root, ignore_errors=True)
    print(f"Finished '{yolo_split_name}': {total_frames} frames converted ({labeled_frames} with drone boxes).")


def write_yaml(class_map: dict):
    yaml_path = OUTPUT_DIR / "fred.yaml"
    if SINGLE_CLASS:
        names_block = "  0: drone\n"
        nc = 1
    else:
        nc = len(class_map)
        names_block = "".join(
            f"  {yolo_id}: {orig_name}\n"
            for orig_name, yolo_id in sorted(class_map.items(), key=lambda x: x[1])
        )

    yaml_content = (
        f"path: {OUTPUT_DIR.resolve()}\n"
        f"train: images/train\n"
        f"val: images/val\n\n"
        f"nc: {nc}\n"
        f"names:\n{names_block}"
    )
    with open(yaml_path, "w", encoding="utf-8") as f:
        f.write(yaml_content)
    print(f"Saved dataset config to {yaml_path}")


if __name__ == "__main__":
    class_mapping = {}
    convert_split(FRED_ROOT / "train", "train", class_mapping)
    convert_split(FRED_ROOT / "test", "val", class_mapping)
    write_yaml(class_mapping)

