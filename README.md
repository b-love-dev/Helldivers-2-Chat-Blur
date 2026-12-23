# Helldivers-2-Chat-Blur
A small Windows overlay that blurs the text chat in Helldivers 2. It's an unofficial fan project, not affiliated with Arrowhead or Sony.
Project blurs the chat window to prevent mallicious communication.

## Requirements

- Windows 10 (version 2004) or newer, PC version of the game
- Python 3
- Game display mode set to borderless or windowed
- Positions and chat detection were set up from 3840x2160 (16:9) screenshots with the English UI. Other setups may need adjustment.

## Install and run

    py -m pip install mss pillow
    py chat_blur.py

## Controls

| Key | Action |
| --- | --- |
| F7 | Turn the top (Galactic War map) box off or back to automatic |
| F8 | Move and resize boxes; press again to save |
| F9 | Hide or show |
| F10 | Quit |

Tab and the Xbox controller View button trigger a temporary blur while the chat moves.

## Notes

- The script only reads the screen and draws its own windows. It does not read or modify game files or memory.
- Use at your own risk: there's no guarantee how anti-cheat treats third-party overlays.
- The blur is hidden from screen capture, so it will not appear in streams or recordings.
