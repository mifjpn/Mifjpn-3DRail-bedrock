import uuid
import time
import shutil
import zipfile
from pathlib import Path

from rail_solver import write_json_nobom
from rail_assets import (
    build_straight_rail_variant,
    build_curved_rail_pbr,
    build_3d_handheld_rails,
    build_pack_icon,
)

BASE_DIR = Path.cwd()
PACK_DIR = BASE_DIR / "Mifjpn-3DRail-Bedrock"
MCPACK_PATH = BASE_DIR / "Mifjpn-3DRail-Bedrock.mcpack"

def package_mcpack(src_dir: Path, mcpack_path: Path):
    if mcpack_path.exists():
        mcpack_path.unlink()
    with zipfile.ZipFile(mcpack_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fp in sorted(src_dir.rglob("*")):
            if fp.is_file():
                zf.write(fp, fp.relative_to(src_dir).as_posix())

def main():
    t0 = time.perf_counter()
    if PACK_DIR.exists():
        shutil.rmtree(PACK_DIR)
    PACK_DIR.mkdir(parents=True, exist_ok=True)
    blocks_dir = PACK_DIR / "textures" / "blocks"

    print("[1/3] Synthesizing 8 Bedrock 128x 3D-relief rail block PBR textures (creosote ties, forged steel, gold & redstone)...")
    rail_variants = [
        ("rail_normal",            "normal",    False, 101),
        ("rail_golden",            "golden",    False, 163),
        ("rail_golden_powered",    "golden",    True,  197),
        ("rail_detector",          "detector",  False, 239),
        ("rail_detector_powered",  "detector",  True,  277),
        ("rail_activator",         "activator", False, 313),
        ("rail_activator_powered", "activator", True,  353),
    ]
    for stem, kind, pwr, seed in rail_variants:
        build_straight_rail_variant(blocks_dir, stem, kind, pwr, seed, res=128)
    build_curved_rail_pbr(blocks_dir, res=128, seed=419)

    print("[2/3] Generating 3D handheld Attachable rail geometries (4 types), hold animations & pack_icon.png...")
    build_3d_handheld_rails(PACK_DIR)
    build_pack_icon(PACK_DIR)

    print("[3/3] Writing manifest.json (min_engine_version: [1, 26, 0]) & packaging Mifjpn-3DRail-Bedrock.mcpack...")
    write_json_nobom(PACK_DIR / "manifest.json", {
        "format_version": 2,
        "header": {
            "name": "Mifjpn 3D Rail PBR (Bedrock)",
            "description": "3D Attachable Handheld Rails & 128x Forged Steel / Gold / Emissive Redstone 3D-Relief Track PBR for Bedrock 26.0+",
            "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, "mifjpn.3d.rail.bedrock.pbr.header.v1")),
            "version": [1, 0, 0],
            "min_engine_version": [1, 26, 0]
        },
        "modules": [{
            "type": "resources",
            "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, "mifjpn.3d.rail.bedrock.pbr.module.v1")),
            "version": [1, 0, 0]
        }],
        "capabilities": ["pbr"]
    })

    package_mcpack(PACK_DIR, MCPACK_PATH)
    elapsed = time.perf_counter() - t0
    print(f"[OK] Built {PACK_DIR.name} in {elapsed:.2f}s -> {MCPACK_PATH.name} ({MCPACK_PATH.stat().st_size / 1024:.1f} KB)")

if __name__ == "__main__":
    main()
