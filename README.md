# Mifjpn 3D Rail PBR — Bedrock Edition

![Bedrock](https://img.shields.io/badge/Bedrock_Edition-26.0%2B-0078D4?style=flat-square)
![Engine](https://img.shields.io/badge/min__engine__version-1.26.0-1f6feb?style=flat-square)
![Tracks](https://img.shields.io/badge/128x_3D_PBR-All_8_Rail_States_%2B_4_Attachables-d97706?style=flat-square)
![Pipeline](https://img.shields.io/badge/RenderDragon-Vibrant_Visuals_PBR-8957e5?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-2ea043?style=flat-square)

Procedural **3D Attachable Handheld Railway Tracks & 128x128 Forged-Steel / Gold / Emissive Redstone 3D-Relief Track PBR Overlay (`Mifjpn-3DRail-Bedrock.mcpack`)** engineered for **Minecraft Bedrock Edition 26.0+** (`min_engine_version: 1.26.0`, RenderDragon / Vibrant Visuals).

外部画像や第三者モデルを使用せず、クレオソート枕木の自然な木目色むら・角度揺らぎ・鍛造I形鋼レール・犬釘リベット・24Kゴールド導体・高輝度レッドストーン発光を備えた統合版全8状態の 128x128 立体法線レール PBR（`_normal` / `_mer`）と、手持ち4種の 3D Attachable レールジオメトリを `NumPy` + `Pillow` から自動合成するオーバーレイパック（MITライセンス）です。

---

## Key Features / 技術仕様

* **All 8 Native Bedrock 128x 3D-Relief Track States (`textures/blocks/rail_*`)**
  * Covers `rail_normal`, `rail_normal_turned` (fanned radial curve), `rail_golden` / `rail_golden_powered`, `rail_detector` / `rail_detector_powered`, and `rail_activator` / `rail_activator_powered`.
  * **Creosote Walnut Sleepers & Forged Steel I-Beams**: Hand-hewn sleeper angle perturbation, contact AO under rail flanges, polished running crowns (`M=242, R=36`) with subtle edge rust patina, gold conductors (`M=238`), and active redstone emissive channels (`E=235..240`).
* **4 Native Bedrock 3D Attachable Handheld Rails (`attachables/*.attachable.json`)**
  * Full 3D first-person & third-person handheld track assemblies for `rail`, `golden_rail`, `detector_rail`, and `activator_rail` with raised twin steel beams and micro-jittered wooden sleepers.

---

## Architecture / モジュール構成

| Path | Description |
| :--- | :--- |
| **`Mifjpn-3DRail-Bedrock.mcpack`** | Compiled Bedrock 26.0+ 3D attachable & 128x 3D-relief PBR rail overlay |
| `Mifjpn-3DRail-Bedrock/` | Unpacked 8 block PBR sets, 4 handheld 3D `.geo.json` & attachables, animations & `pack_icon.png` |
| `rail_solver.py` | Periodic noise perturbation, Gaussian kernel & DirectX (`-Y`) normal/MER serializer |
| `rail_assets.py` | Creosote sleeper & steel/gold/redstone track synthesizer, radial curve solver & 3D attachables |
| `build_rail_bedrock.py` | Clean build & `.mcpack` packager |

---

## Installation & Load Order / 導入と推奨ロード順

Import `Mifjpn-3DRail-Bedrock.mcpack` into Minecraft Bedrock Edition 26.0+ and place it **above** your base texture pack in **Active Resource Packs**:
（`.mcpack` を開くと、統合版へのインポートができます。リソースパック画面でベーステクスチャより**上**に配置してください）

1. **[`Mifjpn-PT-Clouds-Refurbish-Bedrock-Shader.mcpack`](https://github.com/mifjpn/mifjpn-pt-clouds-refurbish-addon)** *(or Clouds / Standard PT shader)*
2. **`Mifjpn-3DRail-Bedrock.mcpack`** — *3D handheld rails & 128x steel/gold/redstone 3D-relief track PBR*
3. **[`Mifjpn-3D-Ladder-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-3D-Ladder-bedrock)** *(3D handheld ladder & 128x roasted-cedar 3D-relief PBR)*
4. **[`Mifjpn-3D-Food-Bedrock.mcpack`](https://github.com/mifjpn/mifjpn-3d-Food-betrock)** *(3D attachable handheld foods & 128x culinary PBR)*
5. **[`Mifjpn-3D-Exp-Bedrock.mcpack`](https://github.com/mifjpn/mifjpn-3D-Exp-bedrock)** *(3D polyhedral experience crystals & Lissajous orbital PBR)*
6. **[`Mifjpn-3D-Bottles-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-3D-bottols-bedrock)** *(3D attachable flasks & 128x refractive PBR bottles)*
7. **[`Mifjpn-Bow-Arrow-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-Bow-Arrow-betrock)** *(128x 3D-relief bow & arrow PBR overlay)*
8. **[`Mifjpn-Fire3D-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-Fire3D-bedrock)** *(3D-relief fire & campfire PBR overlay)*
9. **[`Mifjpn-x128-FastLeaves.mcpack`](https://github.com/mifjpn/Mifjpn-x128-bedrock-texture)** *(Optional opaque foliage overlay)*
10. **[`Mifjpn-x128-Texture.mcpack`](https://github.com/mifjpn/Mifjpn-x128-bedrock-texture)** *(Base 128x128 PBR material pack)*

---

## License

MIT License
