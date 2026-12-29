# Vernissage

See your artwork hanging in a real interior. Drop in an image, type its size, pick a room, a time of day and the weather, and export finished pictures as PNG, JPEG or WebP.

## Use it

Windows, 64-bit, with Node 22 or newer:

```sh
cd app
npm install
npm start        # run it
npm run dist     # build the installer and a portable .exe into release/
```

`Vernissage-Setup-1.0.0.exe` installs the app. `Vernissage-Portable-1.0.0.exe` runs without installing; it unpacks first, so it starts a few seconds slower. The builds are not code-signed, so Windows SmartScreen may ask for confirmation. They are over GitHub's file size limit and are not part of this repository.

1. **Add the artwork.** Drop a file anywhere, paste it, or press Ctrl+O. JPG, PNG, WebP, AVIF, BMP, GIF and TIFF work. If it is a photo of the piece, use *Crop and straighten* and drag the four corners onto it.
2. **Set the size** in centimetres or inches. The room is to scale, so the piece appears at its true size. The link button locks proportions; when unlocked, the image is cropped rather than stretched.
3. **Choose the type.** Painting, mosaic, print, photo, textile and relief each react to light differently. *Surface and depth* fine-tunes texture, shine and thickness.
4. **Pick a room, angle, time and weather.** Lamps and the spotlight can be switched separately.
5. **Place it.** Drag the piece on the wall, or focus the picture and use the arrow keys (Shift moves 10 cm). It snaps to the centre and to hanging height.
6. **Export** with Ctrl+E: any set of angles, 16:9, 3:2, 1:1 or 4:5, up to 8K.

The rooms are rendered at 4K. In an 8K export the artwork is drawn at full 8K detail and the room is enlarged.

Needs 64-bit Windows and a graphics card with WebGL 2. Everything runs on your computer; nothing is uploaded.

## How it works

Every camera angle was path-traced in Blender Cycles as separate layers of light: morning, midday and evening sun, sky, lamps and the picture light. The app mixes those layers for the chosen hour and weather. It also holds a map of the light arriving at the wall, including its direction, so the artwork is lit by the same sun and lamps as the room, casts a matching shadow, and disappears correctly behind lamps and plants.

| Folder | Contents |
|---|---|
| `app/` | The Electron app. |
| `app/rooms/` | Packed rooms the app reads. |
| `studio/` | Blender scripts that build, render and pack the rooms. |

### Add or change a room

Rooms are functions in `studio/rooms.py`. With Blender 5.3 and an NVIDIA RTX card, from `studio/`:

```sh
python fetch_assets.py                  # Poly Haven assets
python fetch_sf.py                      # Sketchfab models, needs SKETCHFAB_TOKEN
./go.sh nordic --mode preview           # quick look, saved in studio/preview
./batch.sh nordic && ./pack_all.sh nordic
```

Finished views are skipped. Delete `studio/out/<room>` to render a room again. `./front.sh <room>` redoes only the front view, where hanging lamps are left out so they never cover the artwork.

`studio/assets` and `studio/out` are large and only needed for rendering rooms. The app does not use them.

### Test

`node test/drive.mjs test/ui.mjs outDir` from `app/` drives the real app. Set `ART` to a folder of test images and `EXP` to an empty export folder.

## Credits

Furniture, textures and skies from [Poly Haven](https://polyhaven.com) (CC0). Sketchfab models under CC BY 4.0, with materials and scale adjusted: see `studio/credits.json` or *Credits* in the app. Fonts: Instrument Sans and Instrument Serif (SIL OFL).
