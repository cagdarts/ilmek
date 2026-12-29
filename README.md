<p align="center"><img src="docs/icon.png" width="112" height="112" alt="An orange cat snake"></p>
<h1 align="center">İLMEK</h1>
<p align="center">A snake arena for kids that runs on a retro handheld, without ads.</p>
<p align="center">
  <a href="https://cagdasagirtas.com/ilmek"><b>▶ Play in your browser</b></a> ·
  <a href="https://github.com/cagdarts/ilmek/releases/latest/download/Ilmek-Anbernic.zip"><b>⬇ Download for Anbernic</b></a><br>
  Free · Open source (MIT) · No ads · Works offline · <a href="README.tr.md">Türkçe</a>
</p>
<p align="center"><img src="docs/handheld.webp" width="720" alt="İLMEK on a drawn blue RG40XX H: a shark snake cuts the axolotl king and collects its yarn while the sticks move"></p>

## Why

Kids love snake arena games. Most of them live on an iPad, surrounded by ads and things to buy.

We wanted to see if the same fun could fit on a small handheld console, with none of that. It can. İLMEK runs on an Anbernic RG40XXH: you switch it on, pick a snake and play. It makes no network connections, has nothing to buy, and shows nothing you didn't ask for.

It was a lovely project to make, and it gives kids a safer place to play.

"İlmek" is Turkish for a loop or a stitch, which is also the main move in the game.

## How to play

Eat yarn and buttons to grow. If your head hits a rival or the edge of the rug, you unravel.

**Pick your snake.** Cat, panda, frog, bunny, dragon, bee, shark or axolotl. All eight are open from the start.

<img src="docs/pick.webp" width="400" alt="Choosing between the animal snakes, then starting a round">

**Close a loop.** Touching your own body doesn't hurt you. It closes a loop, and everything inside counts twice.

<img src="docs/loop.webp" width="400" alt="Closing a loop around dropped yarn for 16 points">

**Unseat the king.** The longest snake swells up and wears the crown, and an arrow shows where it is. Cut in front of it and it drops 90% of its yarn.

<img src="docs/king.webp" width="400" alt="A shark snake cuts the big bunny king and collects its yarn">

| | Anbernic | Browser |
|---|---|---|
| Steer | Left stick or D-pad | Mouse or arrow keys |
| Boost | Right stick, A B X Y or shoulder buttons | Hold the mouse button or Space |
| Pause | START | P |
| Sound | SELECT | M |
| Change language | B on the snake screen | Esc on the snake screen, or the button under the game |
| Quit | MENU, then MENU again | |

On a phone or tablet, the web version shows an on-screen stick and a boost button.

The page on cagdasagirtas.com measures visits and play time with Google Analytics. The downloadable `ilmek.html` and the Anbernic version send nothing.

## Install on an Anbernic

1. Download [Ilmek-Anbernic.zip](https://github.com/cagdarts/ilmek/releases/latest/download/Ilmek-Anbernic.zip) and unzip it.
2. Copy `Ilmek.sh`, the `ilmek` folder and `Imgs/Ilmek.png` into `Roms/APPS` on the SD card. The picture goes into the `Imgs` folder that is already there.
3. Open **APPS** on the console and choose **Ilmek**.

To list it under PORTS as well, copy the contents of [device-ports](device-ports) into `Roms/PORTS`.

Both versions are in Turkish and English. The game asks for the language when it opens, with your last choice already picked.

### Which models?

The package is made for Anbernic consoles with the **Allwinner H700** chip and the original Anbernic system.

| Model | Screen | Status |
|---|---|---|
| **RG40XX H** | 640×480 | ✅ Tested on the real device |
| RG28XX, RG35XX Plus, RG35XX 2024, RG35XX H, RG35XX SP, RG35XX Pro, RG40XX V | 640×480 | Should work, not tried yet |
| RG34XX, RG34XX SP | 720×480 | Should work, not tried yet |
| RG CubeXX | 720×720 | Should work, not tried yet |

On the RG40XX H a frame takes 8 to 15 ms, out of the 33 ms available. The game fits itself to the wider and square screens; we checked that on a computer, not on those consoles. On models without sticks, use the D-pad and the buttons. Other systems, such as muOS or Knulli, haven't been tried.

Got it running on another model? [Tell us](https://github.com/cagdarts/ilmek/issues) and we'll update the table.

## What's new

The version number is on the first two screens of the game.

**[1.2.0](https://github.com/cagdarts/ilmek/releases/tag/v1.2.0)** · 29 December 2026
- The king swells up by about a third, so you know it by its size too. It shrinks back when it loses the crown.
- Every snake gets thicker as it grows.
- The game shows its version number.

**[1.1.0](https://github.com/cagdarts/ilmek/releases/tag/v1.1.0)** · 29 December 2026
- The game opens with a language menu: Türkçe or English.
- The handheld version is fully in English too.

**[1.0.2](https://github.com/cagdarts/ilmek/releases/tag/v1.0.2)** · 28 December 2026
- A damaged save file no longer keeps the game from opening.
- The browser version blocks every outside connection by itself.

**[1.0.1](https://github.com/cagdarts/ilmek/releases/tag/v1.0.1)** · 28 December 2026
- Fixed the browser version freezing when the king came into view.

**[1.0.0](https://github.com/cagdarts/ilmek/releases/tag/v1.0.0)** · 28 December 2026
- First public version, for the browser and the Anbernic RG40XXH.

## Backlog

Next up:

- Score and a top ten table
- Bonuses on the rug, such as a magnet needle
- Make your own snake
- New snakes you unlock by playing, never by paying
- A small ability for each animal
- Difficulty levels
- A short tutorial in the first round

Ideas for later: rugs with their own rules, a giant snake on the last rug, two players on one device, and a gentle reminder to take a break.

Have an idea? [Open an issue](https://github.com/cagdarts/ilmek/issues).

## Build it yourself

You need Python 3 with `numpy` and `Pillow`. The tests also need Node.js and SDL2.

```bash
python3 tools/build.py      # draws the art, makes the sounds, writes dist/ilmek.html
bash tests/run_all.sh       # builds, tests and packs dist/Ilmek-Anbernic.zip
```

- `shared/rules.json` holds the game rules for both versions, `shared/en.json` the English text.
- `web/` is the browser version, `device/` is the handheld version: Python's standard library and the SDL2 already on the console.
- `tools/` draws every picture and makes every sound in code.

The rules use whole numbers only, so the JavaScript and Python versions give exactly the same game. The tests check that.

## Credits

Made by [Çağdaş Ağırtaş](https://cagdasagirtas.com) with Claude Code. Codex helped with the yarn art and sound effects. The characters, art, music and sounds are original.

Gameplay inspired by Snake.io. Not affiliated with Kooapps.

The console picture is our own drawing. Not affiliated with Anbernic. [MIT License](LICENSE).
