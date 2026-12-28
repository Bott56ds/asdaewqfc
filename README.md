# C-PVP Tweaks

**Description:** C-PVP Tweaks by BottMC_YT  
**Minecraft:** 26.2  
**Mod loader:** Fabric  
**Java:** 25 or newer  
**License:** MIT (see `LICENSE`)

C-PVP Tweaks combines the supplied Pearl Size and Item Size mods into one
client mod and one shared configuration menu. Both existing menu shortcuts
(**B** and **N**) open the same **C-PVP Tweaks** screen; neither opens a
separate settings screen anymore.

## Unified menu controls

- **Ender Pearl** — resize held/thrown ender pearls (range 0.00x–3.00x).
- **Golden Apple** — resize golden apples (range 0.00x–1.00x).
- **Totem in Hand** — resize held totems (range 0.00x–1.00x).
- **Totem Pop** — resize the totem pop animation (range 0.00x–2.00x).
- **Reset** — reset all four values to 1.00x.
- **Done** — close the menu and save both settings files.

The menu implementation is in
`src/main/java/com/bottmc/itemsize/UnifiedScreen.java`. The build script
redirects both original menu key handlers to this shared screen, while keeping
the original resizing and rendering mixins from the uploaded JARs.

## Build on GitHub

1. Create a repository named `C-PVP-Tweaks`.
2. Upload every file and folder from this project, preserving folder paths.
3. Commit to `main`.
4. Open **Actions** and select **Build C-PVP Tweaks**. It also runs automatically
   after a push to `main` or `master`.
5. Download the `C-PVP-Tweaks-MC-26.2` artifact from the successful workflow run.
6. Put the JAR in your Minecraft 26.2 Fabric `mods` folder. Do not also install
   the two original mods, because their classes are already included.

## Build locally

Requires Java 25, Gradle 9.5.1, and Python 3. Minecraft 26.2 is unobfuscated, so this project uses the non-remapping `net.fabricmc.fabric-loom` plugin and does not request Mojang mappings. Run:

```bash
gradle --no-daemon compileJava
python tools/merge_jars.py
```

The combined JAR is written to `build/libs/`.

## Source and license note

The two supplied JARs contain compiled `.class` files, not their original
`.java` sources. Their original implementations are retained as binary inputs
in `libs/`; the new combined menu is provided as editable Java source. Before
publishing under MIT, make sure you own or have permission to relicense both
original mod implementations. This project's MIT license cannot grant rights
to code you do not own or control.
