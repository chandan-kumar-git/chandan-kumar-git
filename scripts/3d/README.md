# How the 3D pictures are made

Each project on the profile is a small 3D machine modelled from Python in Blender. It is ray-traced once, then turned into an SVG where only small parts move. The result needs no JavaScript and loads like a normal image.

| File | Job |
|---|---|
| `theme.py` | One backdrop colour per picture |
| `kit.py` | Camera, lights, materials and basic shapes |
| `s_*.py` | One file per machine, plus the desk scene at the top of the page |
| `s_keys.py` | The tech stack keyboard. `s_stack.py` cuts the logos from `logos.json` |
| `s_about.py` | The eight plinths of the bio |
| `contrib.py` | Reads public GitHub numbers for the contribution graph. A weekly GitHub job runs it |
| `s_glass.py` | The glass panels, contact keys and buttons |
| `s_tokens.py` | The small moving objects on the notes, buttons and contact keys |
| `render.py` | Renders the still frames and the moving parts |
| `compose.py` | Adds text and motion, then writes the SVG files |
| `tex/` | Screenshots of the real apps, shown on the screens |

## Rebuild

1. Install Blender 5.2, then `pip install pillow numpy fonttools uharfbuzz`.
2. Run `python scripts/3d/fonts.py` to get the fonts, all with an open licence (OFL): [Special Gothic](https://fonts.google.com/specimen/Special+Gothic) and [Shrikhand](https://fonts.google.com/specimen/Shrikhand). For the currency signs, add `Geist-Bold.ttf` from [Geist](https://vercel.com/font) to `scripts/3d/fonts/`.
3. Render every scene. This takes about ten minutes on a laptop graphics card.

   ```
   blender -b --factory-startup -P scripts/3d/render.py -- full ts nf au rn cv ur vi ar cr gr he ab ap kb kp gl tk
   ```

4. Write the SVG files.

   ```
   python scripts/3d/compose.py assets/3d
   ```

To change only the words or the timing, edit `compose.py` and repeat step 4.

Logos come from [Simple Icons](https://simpleicons.org) (CC0) and [Devicon](https://devicon.dev) (MIT), and the interface icons from [Phosphor](https://phosphoricons.com) (MIT). Each logo belongs to its owner.
