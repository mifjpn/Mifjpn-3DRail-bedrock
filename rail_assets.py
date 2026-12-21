from pathlib import Path
import numpy as np
from PIL import Image

from rail_solver import fbm_2d, blur_2d_pad, height_to_normal_dx, save_pbr_triplet, write_json_nobom

def synthesize_creosote_tie_wood(xx: np.ndarray, yy: np.ndarray, seed: int):
    # Creosote-treated dark walnut railway sleeper wood with weathered grain & natural blotchy mottling
    grain = fbm_2d(xx * 5.0, yy * 26.0, octaves=5, seed=seed)
    rings = 0.5 + 0.5 * np.sin(yy * 78.0 + grain * 5.5)
    mottle = fbm_2d(xx * 4.0 + 1.3, yy * 4.0 + 2.7, octaves=4, seed=seed + 41)
    splits = np.clip((fbm_2d(xx * 7.0, yy * 38.0, octaves=3, seed=seed + 83) - 0.68) * 3.2, 0.0, 1.0)

    c_dark = np.array([0.26, 0.17, 0.10], np.float32)
    c_warm = np.array([0.46, 0.30, 0.17], np.float32)
    c_moss = np.array([0.22, 0.20, 0.13], np.float32)

    w = c_dark * (1.0 - rings[..., None] * 0.65) + c_warm * (rings[..., None] * 0.65)
    m_fac = np.clip((mottle - 0.38) * 1.8, 0.0, 1.0)[..., None]
    w = w * (1.0 - 0.35 * m_fac) + c_moss * (0.35 * m_fac)
    w *= (1.0 - splits[..., None] * 0.42)

    rel = rings * 0.10 + grain * 0.08 - splits * 0.14
    ro = np.clip(182.0 + m_fac[..., 0] * 36.0 - rings * 18.0, 135.0, 238.0)
    return np.clip(w, 0.0, 1.0), rel, ro

def build_straight_rail_variant(
    blocks_dir: Path, stem: str, kind: str, powered: bool, seed: int, res: int = 128
):
    # Bedrock straight rail block texture (128x128, seamless wrap_y=True)
    # kind: "normal", "golden", "detector", "activator"
    ux = np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32)
    vy = np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32)
    yy, xx = np.meshgrid(vy, ux, indexing="ij")

    # 4 Wooden sleepers (ties) with subtle individual angle & width jitter ("ゆらし")
    tie_specs = [
        (2.05 / 16.0,  0.013, 1.06 / 16.0, seed + 11),
        (6.02 / 16.0, -0.016, 1.10 / 16.0, seed + 29),
        (9.96 / 16.0,  0.015, 1.08 / 16.0, seed + 47),
        (13.98 / 16.0,-0.012, 1.07 / 16.0, seed + 71),
    ]

    in_ties = np.zeros((res, res), dtype=bool)
    tie_arch = np.zeros((res, res), dtype=np.float32)
    tie_rgb = np.zeros((res, res, 3), dtype=np.float32)
    tie_rel = np.zeros((res, res), dtype=np.float32)
    tie_ro = np.full((res, res), 195.0, dtype=np.float32)

    for cy_b, slant, hh, t_seed in tie_specs:
        wob = (fbm_2d(xx * 8.0, yy * 8.0, octaves=3, seed=t_seed) - 0.5) * 0.008
        cy = cy_b + slant * (xx - 0.5) + wob
        dy = np.abs(yy - cy) / hh
        span_x = (xx >= 1.15 / 16.0) & (xx <= 14.85 / 16.0)
        here = (dy <= 1.0) & span_x
        arch = np.sqrt(np.clip(1.0 - dy ** 2, 0.0, 1.0))
        end_bevel = np.clip((0.5 - np.abs(xx - 0.5)) * 12.0, 0.25, 1.0)
        wc, wr, wro = synthesize_creosote_tie_wood(xx, yy + cy_b * 2.7, seed=t_seed)

        in_ties = in_ties | here
        tie_arch = np.where(here, arch * end_bevel, tie_arch)
        tie_rgb = np.where(here[..., None], wc, tie_rgb)
        tie_rel = np.where(here, wr, tie_rel)
        tie_ro = np.where(here, wro, tie_ro)

    mask = in_ties.copy()
    rgb = np.where(in_ties[..., None], tie_rgb * (0.58 + 0.50 * tie_arch[..., None]), 0.0)
    height = np.where(in_ties, 0.24 + tie_arch * 0.28 + tie_rel, 0.0)
    metal = np.zeros((res, res), dtype=np.uint8)
    emissive = np.zeros((res, res), dtype=np.uint8)
    rough = np.where(in_ties, np.clip(np.rint(tie_ro), 120, 240).astype(np.uint8), 200)

    # Center mechanism for Powered / Detector / Activator rails
    n_mech = fbm_2d(xx * 24.0, yy * 24.0, octaves=4, seed=seed + 113, px=0, py=24)
    if kind == "golden":
        # Twin gold conductor bars + central redstone energy conduit
        in_cond = ((np.abs(xx - 6.3 / 16.0) <= 0.72 / 16.0) | (np.abs(xx - 9.7 / 16.0) <= 0.72 / 16.0))
        cond_arch = np.maximum(
            np.sqrt(np.clip(1.0 - ((xx - 6.3 / 16.0) / (0.72 / 16.0)) ** 2, 0.0, 1.0)),
            np.sqrt(np.clip(1.0 - ((xx - 9.7 / 16.0) / (0.72 / 16.0)) ** 2, 0.0, 1.0))
        )
        gold_c = np.array([0.96, 0.76, 0.20], np.float32) * (0.65 + 0.48 * cond_arch[..., None]) * (0.88 + 0.22 * n_mech[..., None])
        mask |= in_cond
        rgb = np.where(in_cond[..., None], np.clip(gold_c, 0.0, 1.0), rgb)
        height = np.where(in_cond, 0.46 + cond_arch * 0.26, height)
        metal = np.where(in_cond, 238, metal).astype(np.uint8)
        rough = np.where(in_cond, 44, rough).astype(np.uint8)

        in_rs = (np.abs(xx - 0.5) <= 0.58 / 16.0) & in_ties
        rs_c = np.array([1.0, 0.20, 0.14], np.float32) if powered else np.array([0.44, 0.08, 0.07], np.float32)
        mask |= in_rs
        rgb = np.where(in_rs[..., None], rs_c * (0.82 + 0.30 * n_mech[..., None]), rgb)
        height = np.where(in_rs, 0.54, height)
        emissive = np.where(in_rs, 235 if powered else 18, emissive).astype(np.uint8)
        rough = np.where(in_rs, 52 if powered else 145, rough).astype(np.uint8)

    elif kind == "detector":
        # Central stone pressure pad + redstone sensor border
        in_pad = (np.abs(xx - 0.5) <= 2.35 / 16.0) & (np.abs(yy - 0.5) <= 2.65 / 16.0)
        in_core = (np.abs(xx - 0.5) <= 1.15 / 16.0) & (np.abs(yy - 0.5) <= 1.45 / 16.0)
        in_frame = in_pad & (~in_core)
        stone_c = np.array([0.46, 0.47, 0.50], np.float32) * (0.76 + 0.38 * n_mech[..., None])
        rs_c = np.array([1.0, 0.22, 0.16], np.float32) if powered else np.array([0.48, 0.10, 0.09], np.float32)
        mask |= in_pad
        rgb = np.where(in_frame[..., None], np.clip(stone_c, 0.0, 1.0), rgb)
        rgb = np.where(in_core[..., None], np.clip(rs_c * (0.80 + 0.32 * n_mech[..., None]), 0.0, 1.0), rgb)
        height = np.where(in_frame, 0.58 + n_mech * 0.06, np.where(in_core, 0.64, height))
        emissive = np.where(in_core, 240 if powered else 24, emissive).astype(np.uint8)
        rough = np.where(in_frame, 158, np.where(in_core, 48 if powered else 140, rough)).astype(np.uint8)

    elif kind == "activator":
        # Central dark iron spine + glowing redstone resonator nodes
        in_spine = np.abs(xx - 0.5) <= 0.85 / 16.0
        in_nodes = (np.abs(xx - 0.5) <= 1.35 / 16.0) & ((np.abs(yy - 4.0 / 16.0) <= 0.8 / 16.0) | (np.abs(yy - 12.0 / 16.0) <= 0.8 / 16.0))
        sp_c = np.array([0.24, 0.25, 0.28], np.float32) * (0.75 + 0.35 * n_mech[..., None])
        nd_c = np.array([1.0, 0.26, 0.14], np.float32) if powered else np.array([0.46, 0.11, 0.09], np.float32)
        mask |= in_spine | in_nodes
        rgb = np.where(in_spine[..., None], np.clip(sp_c, 0.0, 1.0), rgb)
        rgb = np.where(in_nodes[..., None], np.clip(nd_c, 0.0, 1.0), rgb)
        height = np.where(in_spine, 0.50, height)
        height = np.where(in_nodes, 0.66, height)
        metal = np.where(in_spine, 205, metal).astype(np.uint8)
        emissive = np.where(in_nodes, 238 if powered else 20, emissive).astype(np.uint8)
        rough = np.where(in_spine, 82, np.where(in_nodes, 46 if powered else 135, rough)).astype(np.uint8)

    # Twin I-beam forged steel running rails (at x = 3.55/16 and 12.45/16) + tie plates & spikes
    r_centers = (3.55 / 16.0, 12.45 / 16.0)
    rail_hw = 0.98 / 16.0
    dl = np.abs(xx - r_centers[0]) / rail_hw
    dr = np.abs(xx - r_centers[1]) / rail_hw
    in_rail_l = dl <= 1.0
    in_rail_r = dr <= 1.0
    in_rails = in_rail_l | in_rail_r
    rail_crown = np.where(in_rail_l, np.sqrt(np.clip(1.0 - dl ** 2, 0.0, 1.0)), np.where(in_rail_r, np.sqrt(np.clip(1.0 - dr ** 2, 0.0, 1.0)), 0.0))

    # Contact AO cast by steel rails onto wooden ties
    rail_ao = blur_2d_pad(in_rails.astype(np.float32)[..., None], sigma=2.2, wrap_y=True)[..., 0]
    rgb = np.where(in_ties[..., None] & (~in_rails[..., None]), rgb * (1.0 - 0.34 * rail_ao[..., None]), rgb)

    steel_n = fbm_2d(xx * 18.0, yy * 32.0, octaves=4, seed=seed + 151, px=0, py=32)
    rust_patina = np.clip((steel_n - 0.56) * 2.1, 0.0, 1.0) * (1.0 - rail_crown * 0.85)
    steel_base = (
        np.array([0.66, 0.70, 0.75], np.float32) * (0.54 + 0.58 * (rail_crown ** 1.4)[..., None]) * (0.88 + 0.20 * steel_n[..., None])
        + np.array([0.44, 0.23, 0.12], np.float32) * rust_patina[..., None] * 0.55
    )

    # Wrought-iron spikes flanking rails on each tie
    in_spikes = np.zeros((res, res), dtype=bool)
    spike_dome = np.zeros((res, res), dtype=np.float32)
    for cy_b, slant, _, _ in tie_specs:
        for rc in r_centers:
            for side in (-1.0, 1.0):
                sx = rc + side * (1.28 / 16.0)
                sy = cy_b + slant * (sx - 0.5)
                sr = np.sqrt(((xx - sx) / 0.018) ** 2 + ((yy - sy) / 0.018) ** 2)
                sh = sr <= 1.0
                in_spikes |= sh
                spike_dome = np.maximum(spike_dome, np.where(sh, np.sqrt(np.clip(1.0 - sr ** 2, 0.0, 1.0)), 0.0))

    mask |= in_rails | in_spikes
    rgb = np.where(in_rails[..., None], np.clip(steel_base, 0.0, 1.0), rgb)
    height = np.where(in_rails, 0.62 + rail_crown * 0.34, height)
    metal = np.where(in_rails, np.clip(np.rint(242.0 - rust_patina * 75.0), 140, 248), metal).astype(np.uint8)
    rough = np.where(in_rails, np.clip(np.rint(36.0 + (1.0 - rail_crown) * 58.0 + rust_patina * 65.0), 28, 165), rough).astype(np.uint8)

    sp_col = np.array([0.26, 0.25, 0.27], np.float32) * (0.65 + 0.50 * spike_dome[..., None])
    rgb = np.where(in_spikes[..., None] & (~in_rails[..., None]), np.clip(sp_col, 0.0, 1.0), rgb)
    height = np.where(in_spikes & (~in_rails), 0.72 + spike_dome * 0.22, height)
    metal = np.where(in_spikes & (~in_rails), 215, metal).astype(np.uint8)
    rough = np.where(in_spikes & (~in_rails), 74, rough).astype(np.uint8)

    alpha = np.where(mask, 255, 0).astype(np.uint8)
    rgba = np.concatenate([np.clip(np.rint(rgb * 255.0), 0, 255).astype(np.uint8), alpha[..., None]], axis=-1)
    norm = height_to_normal_dx(height, strength=4.6, wrap_y=True)
    mer = np.stack([metal, emissive, rough, np.full((res, res), 255, dtype=np.uint8)], axis=-1)
    save_pbr_triplet(blocks_dir, stem, rgba, norm, mer)

def build_curved_rail_pbr(blocks_dir: Path, res: int = 128, seed: int = 577):
    # Vanilla Bedrock `rail_normal_turned`: quarter-circle curve connecting Bottom edge (y=1) and Right edge (x=1)
    # Center of curvature at (x=1.0, y=1.0): inner rail r = 3.55/16, outer rail r = 12.45/16
    ux = np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32)
    vy = np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32)
    yy, xx = np.meshgrid(vy, ux, indexing="ij")

    dx = 1.0 - xx
    dy = 1.0 - yy
    rad = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)  # 0 (bottom-right along y=1) .. pi/2 (top-right along x=1)

    # 4 Radial fanned wooden sleepers with organic angular jitter
    tie_angles = [
        (0.11 * np.pi,  0.012, 0.068, seed + 13),
        (0.24 * np.pi, -0.015, 0.070, seed + 31),
        (0.37 * np.pi,  0.014, 0.069, seed + 53),
        (0.45 * np.pi, -0.011, 0.067, seed + 79),
    ]

    in_ties = np.zeros((res, res), dtype=bool)
    tie_arch = np.zeros((res, res), dtype=np.float32)
    tie_rgb = np.zeros((res, res, 3), dtype=np.float32)
    tie_rel = np.zeros((res, res), dtype=np.float32)
    tie_ro = np.full((res, res), 195.0, dtype=np.float32)

    for a0, jit_a, half_arc, t_seed in tie_angles:
        wob = (fbm_2d(xx * 8.0, yy * 8.0, octaves=3, seed=t_seed) - 0.5) * 0.014
        da = np.abs((ang + wob) - (a0 + jit_a * (rad - 0.5))) * np.maximum(rad, 0.18) / half_arc
        in_span = (rad >= 1.25 / 16.0) & (rad <= 14.85 / 16.0) & (ang >= -0.04) & (ang <= 0.54 * np.pi)
        here = (da <= 1.0) & in_span
        arch = np.sqrt(np.clip(1.0 - da ** 2, 0.0, 1.0))

        # Radial wood coordinates
        wc, wr, wro = synthesize_creosote_tie_wood(rad, ang * 0.8 + a0, seed=t_seed)
        in_ties |= here
        tie_arch = np.where(here, arch, tie_arch)
        tie_rgb = np.where(here[..., None], wc, tie_rgb)
        tie_rel = np.where(here, wr, tie_rel)
        tie_ro = np.where(here, wro, tie_ro)

    r_inner, r_outer = 3.55 / 16.0, 12.45 / 16.0
    rail_hw = 0.98 / 16.0
    di = np.abs(rad - r_inner) / rail_hw
    do = np.abs(rad - r_outer) / rail_hw
    in_ri = (di <= 1.0) & (xx <= 1.0) & (yy <= 1.0)
    in_ro = (do <= 1.0) & (xx <= 1.0) & (yy <= 1.0)
    in_rails = in_ri | in_ro
    rail_crown = np.where(in_ri, np.sqrt(np.clip(1.0 - di ** 2, 0.0, 1.0)), np.where(in_ro, np.sqrt(np.clip(1.0 - do ** 2, 0.0, 1.0)), 0.0))

    steel_n = fbm_2d(xx * 22.0, yy * 22.0, octaves=4, seed=seed + 109)
    rust_p = np.clip((steel_n - 0.56) * 2.1, 0.0, 1.0) * (1.0 - rail_crown * 0.85)
    steel_c = (
        np.array([0.66, 0.70, 0.75], np.float32) * (0.54 + 0.58 * (rail_crown ** 1.4)[..., None]) * (0.88 + 0.20 * steel_n[..., None])
        + np.array([0.44, 0.23, 0.12], np.float32) * rust_p[..., None] * 0.55
    )

    rail_ao = blur_2d_pad(in_rails.astype(np.float32)[..., None], sigma=2.2)[..., 0]
    rgb = np.where(in_ties[..., None], tie_rgb * (0.58 + 0.50 * tie_arch[..., None]) * (1.0 - 0.34 * rail_ao[..., None]), 0.0)
    rgb = np.where(in_rails[..., None], np.clip(steel_c, 0.0, 1.0), rgb)

    height = np.where(in_ties, 0.24 + tie_arch * 0.28 + tie_rel, 0.0)
    height = np.where(in_rails, 0.62 + rail_crown * 0.34, height)

    metal = np.where(in_rails, np.clip(np.rint(242.0 - rust_p * 75.0), 140, 248), 0).astype(np.uint8)
    rough = np.where(in_rails, np.clip(np.rint(36.0 + (1.0 - rail_crown) * 58.0 + rust_p * 65.0), 28, 165), np.clip(np.rint(tie_ro), 120, 240)).astype(np.uint8)

    mask = in_ties | in_rails
    rgba = np.concatenate([np.clip(np.rint(rgb * 255.0), 0, 255).astype(np.uint8), np.where(mask, 255, 0).astype(np.uint8)[..., None]], axis=-1)
    norm = height_to_normal_dx(height, strength=4.6, wrap_y=False)
    mer = np.stack([metal, np.zeros((res, res), dtype=np.uint8), rough, np.full((res, res), 255, dtype=np.uint8)], axis=-1)
    save_pbr_triplet(blocks_dir, "rail_normal_turned", rgba, norm, mer)

def build_3d_handheld_rails(pack_root: Path):
    # Native Bedrock 3D Attachable Handheld Geometries for all 4 rail item types:
    # minecraft:rail, minecraft:golden_rail, minecraft:detector_rail, minecraft:activator_rail
    ent_tex_dir = pack_root / "textures" / "entity" / "mifjpn_rails"
    models_dir = pack_root / "models" / "entity"
    att_dir = pack_root / "attachables"

    s = 64
    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, s, endpoint=False, dtype=np.float32), np.linspace(0.0, 1.0, s, endpoint=False, dtype=np.float32), indexing="ij")
    wc, wr, wro = synthesize_creosote_tie_wood(xx * 2.0, yy * 2.0, seed=701)
    n1 = fbm_2d(xx * 20.0, yy * 20.0, octaves=4, seed=733)

    tl = (xx < 0.5) & (yy < 0.5)   # Wooden sleepers
    tr = (xx >= 0.5) & (yy < 0.5)  # Steel I-beams
    bl = (xx < 0.5) & (yy >= 0.5)  # Accent (Iron spike / Gold bar / Stone pad)
    br = (xx >= 0.5) & (yy >= 0.5) # Active Redstone core

    variants_3d = [
        ("rail",           (0.30, 0.31, 0.34), 215, 72,  (0.26, 0.27, 0.30),   0),
        ("golden_rail",    (0.96, 0.76, 0.20), 238, 42,  (0.98, 0.20, 0.14), 225),
        ("detector_rail",  (0.48, 0.49, 0.52),   0, 156, (0.98, 0.22, 0.16), 230),
        ("activator_rail", (0.24, 0.25, 0.28), 205, 78,  (1.00, 0.26, 0.14), 228),
    ]

    for item_id, acc_c, acc_m, acc_r, rs_c, rs_e in variants_3d:
        steel_c = np.array([0.68, 0.72, 0.77], np.float32) * (0.78 + 0.32 * n1[..., None])
        ac = np.array(acc_c, dtype=np.float32) * (0.78 + 0.32 * n1[..., None])
        rc = np.array(rs_c, dtype=np.float32) * (0.80 + 0.28 * n1[..., None])

        rgb = np.zeros((s, s, 3), dtype=np.float32)
        rgb = np.where(tl[..., None], wc, rgb)
        rgb = np.where(tr[..., None], np.clip(steel_c, 0.0, 1.0), rgb)
        rgb = np.where(bl[..., None], np.clip(ac, 0.0, 1.0), rgb)
        rgb = np.where(br[..., None], np.clip(rc, 0.0, 1.0), rgb)

        h = np.where(tl, 0.44 + wr, np.where(tr, 0.76 + n1 * 0.08, np.where(bl, 0.64 + n1 * 0.08, 0.70)))
        m = np.where(tr, 240, np.where(bl, acc_m, 0)).astype(np.uint8)
        e = np.where(br, rs_e, 0).astype(np.uint8)
        r = np.where(tl, np.clip(np.rint(wro), 120, 238), np.where(tr, 38, np.where(bl, acc_r, 52))).astype(np.uint8)

        rgba = np.concatenate([np.clip(np.rint(rgb * 255.0), 0, 255).astype(np.uint8), np.full((s, s, 1), 255, dtype=np.uint8)], axis=-1)
        norm = height_to_normal_dx(h, strength=3.8, wrap_y=False)
        mer = np.stack([m, e, r, np.full((s, s), 255, dtype=np.uint8)], axis=-1)
        atlas_stem = f"rail3d_{item_id}"
        save_pbr_triplet(ent_tex_dir, atlas_stem, rgba, norm, mer)

        # Build 3D Geometry with 4 jittered wooden sleepers + raised twin steel I-beam rails + variant center mechanism
        bones = [
            {"name": "root_item", "pivot": [0, 0, 0], "binding": "q.item_slot_to_bone_name(c.item_slot)"},
            {
                "name": "rail_track",
                "parent": "root_item",
                "pivot": [0, 1, 0],
                "cubes": [
                    {"origin": [-4.8, 0.9, -8.0], "size": [1.7, 1.3, 16.0], "uv": [32, 0]},
                    {"origin": [3.1,  0.9, -8.0], "size": [1.7, 1.3, 16.0], "uv": [32, 0]}
                ]
            },
            {"name": "tie_1", "parent": "rail_track", "pivot": [0, 0.5, -5.9], "rotation": [0.0,  1.2, 0.0], "cubes": [{"origin": [-6.8, 0.0, -6.8], "size": [13.6, 1.0, 1.9], "uv": [0, 0]}]},
            {"name": "tie_2", "parent": "rail_track", "pivot": [0, 0.5, -2.0], "rotation": [0.0, -1.4, 0.0], "cubes": [{"origin": [-6.8, 0.0, -2.9], "size": [13.6, 1.0, 1.9], "uv": [0, 0]}]},
            {"name": "tie_3", "parent": "rail_track", "pivot": [0, 0.5,  2.0], "rotation": [0.0,  1.3, 0.0], "cubes": [{"origin": [-6.8, 0.0,  1.1], "size": [13.6, 1.0, 1.9], "uv": [0, 0]}]},
            {"name": "tie_4", "parent": "rail_track", "pivot": [0, 0.5,  5.9], "rotation": [0.0, -1.1, 0.0], "cubes": [{"origin": [-6.8, 0.0,  5.0], "size": [13.6, 1.0, 1.9], "uv": [0, 0]}]},
        ]

        if item_id == "golden_rail":
            bones.append({
                "name": "power_core", "parent": "rail_track", "pivot": [0, 1, 0],
                "cubes": [
                    {"origin": [-2.3, 0.75, -7.8], "size": [1.1, 1.0, 15.6], "uv": [0, 32]},
                    {"origin": [1.2,  0.75, -7.8], "size": [1.1, 1.0, 15.6], "uv": [0, 32]},
                    {"origin": [-0.55, 0.65, -7.6], "size": [1.1, 0.9, 15.2], "uv": [32, 32]}
                ]
            })
        elif item_id == "detector_rail":
            bones.append({
                "name": "detector_pad", "parent": "rail_track", "pivot": [0, 1, 0],
                "cubes": [
                    {"origin": [-2.3, 0.8, -2.5], "size": [4.6, 0.9, 5.0], "uv": [0, 32]},
                    {"origin": [-1.2, 1.05, -1.4], "size": [2.4, 0.8, 2.8], "uv": [32, 32]}
                ]
            })
        elif item_id == "activator_rail":
            bones.append({
                "name": "activator_spine", "parent": "rail_track", "pivot": [0, 1, 0],
                "cubes": [
                    {"origin": [-0.75, 0.75, -7.8], "size": [1.5, 0.95, 15.6], "uv": [0, 32]},
                    {"origin": [-1.3,  0.95, -4.4], "size": [2.6, 1.0, 1.6],  "uv": [32, 32]},
                    {"origin": [-1.3,  0.95,  2.8], "size": [2.6, 1.0, 1.6],  "uv": [32, 32]}
                ]
            })

        geo_id = f"geometry.mifjpn.{item_id}_3d"
        write_json_nobom(models_dir / f"mifjpn_{item_id}_3d.geo.json", {
            "format_version": "1.12.0",
            "minecraft:geometry": [{
                "description": {
                    "identifier": geo_id,
                    "texture_width": 64,
                    "texture_height": 64,
                    "visible_bounds_width": 2,
                    "visible_bounds_height": 2,
                    "visible_bounds_offset": [0, 0.25, 0]
                },
                "bones": bones
            }]
        })

        write_json_nobom(att_dir / f"{item_id}.attachable.json", {
            "format_version": "1.10.0",
            "minecraft:attachable": {
                "description": {
                    "identifier": f"minecraft:{item_id}",
                    "materials": {
                        "default": "entity_alphatest",
                        "enchanted": "entity_alphatest_glint"
                    },
                    "textures": {
                        "default": f"textures/entity/mifjpn_rails/{atlas_stem}",
                        "enchanted": "textures/misc/enchanted_item_glint"
                    },
                    "geometry": {
                        "default": geo_id
                    },
                    "animations": {
                        "fp_hold": "animation.mifjpn.rail.first_person",
                        "tp_hold": "animation.mifjpn.rail.third_person"
                    },
                    "scripts": {
                        "animate": [
                            {"fp_hold": "c.is_first_person"},
                            {"tp_hold": "!c.is_first_person"}
                        ]
                    },
                    "render_controllers": ["controller.render.default"]
                }
            }
        })

    write_json_nobom(pack_root / "animations" / "mifjpn_rails_3d.animation.json", {
        "format_version": "1.8.0",
        "animations": {
            "animation.mifjpn.rail.first_person": {
                "loop": True,
                "bones": {
                    "root_item": {
                        "position": [1.8, -2.2, -1.6],
                        "rotation": [52.0, -24.0, -10.0],
                        "scale": 0.56
                    }
                }
            },
            "animation.mifjpn.rail.third_person": {
                "loop": True,
                "bones": {
                    "root_item": {
                        "position": [0.0, 1.2, -1.8],
                        "rotation": [78.0, 6.0, 0.0],
                        "scale": 0.52
                    }
                }
            }
        }
    })

def build_pack_icon(pack_root: Path):
    # 128x128 showcase icon: Standard Iron Rail & Powered Golden Redstone Rail crossed dynamically
    blocks_dir = pack_root / "textures" / "blocks"
    r_std = Image.open(blocks_dir / "rail_normal.png").convert("RGBA").resize((82, 82), Image.Resampling.LANCZOS).rotate(14.0, Image.Resampling.BICUBIC)
    r_pwr = Image.open(blocks_dir / "rail_golden_powered.png").convert("RGBA").resize((86, 86), Image.Resampling.LANCZOS).rotate(-11.0, Image.Resampling.BICUBIC)

    res = 128
    yy, xx = np.meshgrid(np.linspace(-1.0, 1.0, res, dtype=np.float32), np.linspace(-1.0, 1.0, res, dtype=np.float32), indexing="ij")
    r = np.sqrt(xx * xx + yy * yy)
    bg = (
        np.array([0.07, 0.08, 0.11], np.float32) * (1.0 - np.clip(r * 0.55, 0.0, 0.72))[..., None]
        + np.array([0.48, 0.18, 0.12], np.float32) * np.exp(-(r ** 2) * 2.3)[..., None] * 0.62
    )
    border = ((np.abs(xx) > 0.92) | (np.abs(yy) > 0.92)) & ((np.abs(xx) < 0.97) & (np.abs(yy) < 0.97))
    bg = np.where(border[..., None], np.array([0.94, 0.72, 0.24], np.float32), bg)
    canvas = bg.copy()

    for im, ox, oy in [(r_std, 6, 24), (r_pwr, 36, 18)]:
        sp = np.array(im, dtype=np.float32) / 255.0
        sz = sp.shape[0]
        sh_a = sp[..., 3:4] * 0.48
        canvas[oy + 4:oy + 4 + sz, ox + 3:ox + 3 + sz] *= (1.0 - sh_a)
        fg_a = sp[..., 3:4]
        sub = canvas[oy:oy + sz, ox:ox + sz]
        canvas[oy:oy + sz, ox:ox + sz] = sub * (1.0 - fg_a) + sp[..., :3] * fg_a

    u8 = np.concatenate([np.clip(np.rint(np.clip(canvas, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8), np.full((res, res, 1), 255, dtype=np.uint8)], axis=-1)
    Image.fromarray(u8, mode="RGBA").save(pack_root / "pack_icon.png", format="PNG", compress_level=5)
