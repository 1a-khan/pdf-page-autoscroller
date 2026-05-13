## Install

```bash
python3 -m pip install --user pyautogui
```

## Run

Scroll down by a small amount after 10 seconds of mouse-idle (optionally click first):

```bash
python3 mouse_mover.py --timeout 30 --scroll -1 --click left --failsafe
```

Move the mouse slightly (and optionally click) after idle:

```bash
python3 mouse_mover.py --timeout 120 --dx 1 --dy 1 --click left --failsafe
```

Scroll without clicking:

```bash
python3 mouse_mover.py --timeout 10 --scroll -1 --failsafe
```
