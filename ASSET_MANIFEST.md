# Character inventory

The [file manifest](config/character.json) binds every required private file to its exact relative path, size and SHA-256 digest. Setup validates all 85 files. The archive uses the same path layout and contains no controller, memory or credentials. Preserve the private artwork separately until its redistribution rights are established. Git LFS is unnecessary for the review candidate.

## In the source tree

- [Normal gestures](assets/previews/judas.gif) and [Power Mode](assets/previews/power-mode.gif) are silent display previews from JUDAS Motion Studio V2. Both are separate from the 85 runtime files and excluded from the software license. See [README media](THIRD_PARTY_NOTICES.md#readme-media).

- Python adapter in src/bridge.py and UI event mapping in src/main.py
- Scenes, rig, expressions, choreography, material programs, tests and engine settings in character/
- `assembly.gdshaderinc`, `cloth.gdshader`, `director.gd`, `face.gdshader`, `harness.gd`, `limbs.gd`, `live.gd`, `live.tscn`, `measure.gd`, `phrases.json`, `plate.gdshader`, `project.godot`, `puppet.gd`, `sequences.gd`, `shell.gdshader`, `studio.gd`, `studio.tscn`, `surface.gdshader`, `verify.gd`

## Private runtime pack

- character/art/Judas.ico is the tray and application icon.
- character/assets contains the following PNG layers. Mouth indices drive speech. Limbs and harness scripts position hands, sleeves and armor. Shaders and the director combine these with eyes, skin, hoodie, lighting and prop layers.
- `arc.png`, `armL.png`, `armR.png`, `blank.png`, `body.png`, `brace.png`, `cheeks.png`, `chin.png`, `cross.png`, `crown.png`, `cuirass.png`, `cup.png`, `curl.png`, `ear.png`, `fan.png`, `folding_fan.png`, `fore.png`, `front.png`, `gauntlet_chin.png`, `gauntlet_fist.png`, `gauntlet_grip.png`, `gauntlet_open.png`, `gauntlet_point.png`, `gauntlet_rest.png`, `gauntlet_salute.png`, `gauntlet_tap.png`, `glove_chin.png`, `glove_fist.png`, `glove_grip.png`, `glove_open.png`, `glove_point.png`, `glove_rest.png`, `glove_salute.png`, `glove_tap.png`, `gorget.png`, `grip.png`, `head.png`, `helmet.png`, `jaw.png`, `legs.png`, `light.png`, `liner.png`, `lining.png`, `metalL.png`, `metalR.png`, `mouth0.png`, `mouth1.png`, `mouth10.png`, `mouth11.png`, `mouth12.png`, `mouth13.png`, `mouth14.png`, `mouth15.png`, `mouth2.png`, `mouth3.png`, `mouth4.png`, `mouth5.png`, `mouth6.png`, `mouth7.png`, `mouth8.png`, `mouth9.png`, `optics.png`, `plate_fore.png`, `plate_upper.png`, `rail.png`, `raised.png`, `reach.png`, `sabatons.png`, `shrugL.png`, `shrugR.png`, `suit.png`, `tap.png`, `temple.png`, `upper.png`
- character/sound contains five studio speech samples and their timing files. The shared rig loads them on startup. They are separate from live speech.
- `line0.json`, `line0.wav`, `line1.json`, `line1.wav`, `line2.json`, `line2.wav`, `line3.json`, `line3.wav`, `line4.json`, `line4.wav`

## Editable preservation

The local editable archive contains installed source, studio authoring code and earlier 3D experiments. Its separate archive-contents.json lists every private member with its original project-relative path and SHA-256. The following lists use filenames only to avoid publishing private paths. The character is a 2.5D runtime. Blender and the original reference images are authoring materials, not startup prerequisites.

**Current studio tools** — `Build-Art.ps1`, `Build-Helmet.ps1`, `Build-Layers.ps1`, `Build-Motion.ps1`, `Build-Proof.ps1`, `Capture.ps1`, `Encode.ps1`, `HelmetArt.cs`, `LayerArt.cs`, `Measure.ps1`, `MotionArt.cs`, `Proof.cs`, `RigArt.cs`, `Sheets.ps1`, `face_test.gd`, `validate.py`

**Blender sources** — `arm_repair.blend`, `blink_test.blend`, `chibi_judas.blend`, `chibi_judas_arm_test.blend`, `chibi_judas_arm_test1.blend`, `chibi_judas_movement_work.blend`, `chibi_judas_rig.blend`, `cleanup_test.blend`, `head_test.blend`, `idle_test.blend`, `idle_test1.blend`, `leg_test.blend`

**Earlier scene and mesh exports** — `chibi_judas.tscn`, `head_preview.tscn`, `head_test.glb`, `idle_arm3.glb`, `idle_arm3_preview.tscn`, `idle_runtime_test.tscn`, `judas_idle_test2.glb`, `listen_test.glb`, `white_mesh.glb`

Keep the versioned studio archive, image references, alternate art, Blender backups and texture folders private. Check Blender external links after extraction. Historical build tools retain their original local assumptions and may need manual path adjustments. Films, desktop captures and development videos do not belong in the publication tree.

## External components

Required for the desktop experience are the standard Godot 4.5.1 engine, Windows transparency and a compatible OpenGL driver, Qt for Python and the packages in [requirements.lock](requirements.lock). Audio, inference and verification files are described in [MODEL_SETUP.md](MODEL_SETUP.md). Editing the original studio tools additionally requires Windows PowerShell, the .NET drawing/compiler stack used by those scripts and Blender for the older 3D sources. Godot generates imports, UIDs and caches locally. Do not copy an old .godot directory.
