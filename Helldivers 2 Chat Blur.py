"""Two blur boxes for Helldivers 2 (Windows 10 2004 or newer).

F7  turn box 2 (top centre) off / back to automatic
F8  move/resize mode (left-drag moves, right-drag resizes), F8 again to lock
F9  hide / show
F10 quit

Needs: pip install mss pillow
It only draws its own window on top; it never touches the game's files or memory.
"""
import base64
import ctypes
import io
import json
import statistics
import time
import tkinter as tk
from pathlib import Path

import mss
from PIL import Image, ImageChops, ImageFilter, ImageTk

user32 = ctypes.windll.user32
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # correct pixels on scaled displays
except Exception:
    user32.SetProcessDPIAware()

CONFIG = Path(__file__).with_name("chat_blur_positions.json")
root = tk.Tk()
root.withdraw()  # the two boxes are their own windows
sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()


def spot(left, top, right, bottom):  # fractions of the screen
    return {"x": round(left * sw), "y": round(top * sh),
            "w": round((right - left) * sw), "h": round((bottom - top) * sh)}


boxes = [spot(0.794, 0.756, 0.984, 0.887),  # ship and mission: bottom right
         spot(0.407, 0.000, 0.597, 0.135),  # Galactic War map: top centre
         spot(0.794, 0.362, 0.984, 0.485)]  # mission with Tab map open
boxes.append(spot(0.794, 0.362, 0.984, 0.887))  # whole path, used while chat moves
try:
    saved = json.loads(CONFIG.read_text())
    if isinstance(saved, dict):  # settings from the one-box version
        saved = [saved]
    for box, old in zip(boxes, saved):
        box.update(old)
except (OSError, ValueError, TypeError):
    pass

editing = False
visible = True
sct = mss.mss()


class BlurBox:
    def __init__(self, number, box):
        self.number, self.box, self.drag = number, box, None
        self.shown = True
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.999)  # layered window, needed for click-through
        self.label = tk.Label(self.win, bd=0, bg="#111111", fg="white", compound="center")
        self.label.pack(fill="both", expand=True)
        self.place()
        self.win.update()
        self.hwnd = user32.GetAncestor(self.win.winfo_id(), 2)
        # Hide from screen capture so the box doesn't blur its own picture
        self.can_blur = bool(user32.SetWindowDisplayAffinity(self.hwnd, 0x11))
        self.label.bind("<ButtonPress-1>", self.start_drag)
        self.label.bind("<ButtonPress-3>", self.start_drag)
        self.label.bind("<B1-Motion>", lambda e: self.do_drag(e, False))
        self.label.bind("<B3-Motion>", lambda e: self.do_drag(e, True))

    def place(self):
        b = self.box
        self.win.geometry(f"{b['w']}x{b['h']}+{b['x']}+{b['y']}")

    def click_through(self, on):
        style = user32.GetWindowLongW(self.hwnd, -20)
        style |= 0x80000 | 0x80 | 0x08000000  # layered, no taskbar icon, no focus
        style = style | 0x20 if on else style & ~0x20
        user32.SetWindowLongW(self.hwnd, -20, style)

    def start_drag(self, e):
        self.drag = (e.x_root, e.y_root, dict(self.box))

    def do_drag(self, e, resize):
        if not editing or self.drag is None:
            return
        sx, sy, old = self.drag
        dx, dy = e.x_root - sx, e.y_root - sy
        if resize:
            self.box["w"], self.box["h"] = max(80, old["w"] + dx), max(40, old["h"] + dy)
        else:
            self.box["x"], self.box["y"] = old["x"] + dx, old["y"] + dy
        self.place()

    def refresh(self):
        b = self.box
        text = f"BOX {self.number}: drag / right-drag, F8 = lock" if editing else ""
        if self.can_blur:
            shot = sct.grab({"left": b["x"], "top": b["y"],
                             "width": b["w"], "height": b["h"]})
            img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
            small = img.resize((max(1, b["w"] // 8), max(1, b["h"] // 8)))
            img = small.filter(ImageFilter.GaussianBlur(2)).resize(img.size)
            self.label.image = ImageTk.PhotoImage(img)
            self.label.config(image=self.label.image, text=text)
        else:
            self.label.config(text=text)  # fallback: plain dark box
        self.win.attributes("-topmost", True)


windows = [BlurBox(n, box) for n, box in enumerate(boxes, 1)]
held = set()
tab_was_down = False
cover_until = 0.0  # both Tab-related spots stay blurred until this time

# Picture of the "OPEN CHAT" bar under the top chat; box 2 shows only when it's there
TEMPLATE = Image.open(io.BytesIO(base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAJsAAAAYCAAAAADILtAmAAABLUlEQVR4Xu1W7Q7DIAiUpe//yi4V"
    "xbMgli7ptqT3p7YKHJ+WUko5WSDz65143WksiIfbNRhxo+9XGmOLubS3zTXq2RHMtsoQN27oakW6"
    "m6DTec2mMnhRDovguJ/laB8Y5QRyI3uYCNQ2ssJwqjhwuD31ReRAALidyFVzmI1Xdf3FA81yWsJb"
    "aZeV8Oi94PuFGJwwPdIRMo/VRM+CKtymwnEMqV6jWtb+DPW21qPRVJZn1UB51noMoNGWVq0jN69W"
    "Y1h11TkIt8mM8dALWE09yp6+1lIqiiN6L+A4CmB6i3yeBchpWJlXn4GsFjWW8dh/iFwMaxyIryQt"
    "PyN31t5+TMrQxDuwgZETyVBVh+LWLCtq+EFt4nAxJM3zIvTL/+Sepw/+D3s+zXqbl+hteAOJzUdH"
    "Rr2uXAAAAABJRU5ErkJggg=="))).convert("L")
# The same bar during a mission, where the text is smaller
MISSION = Image.open(io.BytesIO(base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAJsAAAAYCAAAAADILtAmAAABEElEQVR4Xu2WYRPCIAiGpev//2U7"
    "Bgo6SPRqubueL7Pa5BVeWJBSyskCzG+v5HFlsEnupu331SSMvO0i7XY13YWnEgLONKnwsAEZO7I8"
    "Vocd+CLDCX8io9Dl2AZXZXg5LlLaAtLUht2SYAnlU6tAZ4FUyXlMpBeG0iiSvo/O+6Z3+IEWzGsg"
    "mOqF9e7UrxX7FdOBoSLhWr+tgYJKStuqnqyqTObdKWhtoUNrzg+wkT5D1ZZhbuPabF19nHRwn1LH"
    "BKVL3ibFiWEa60CORh6j3ll5eCA7bPttwOSAjKVN+a3kpN9XlRcrXLV690fR47nFOlntyCg8fteY"
    "03Yt7n/LiCG+DGqzZGwg7c8ibi9sUNQXhhE+QWb/Y0EAAAAASUVORK5CYII="))).convert("L")
last_seen = {1: 0.0, 2: 0.0, 3: 0.0}
# Where that bar sits for each box, as fractions of the screen
BARS = {1: (0.79740, 0.89491, 0.87813, 0.91713),
        2: (0.40990, 0.14259, 0.49063, 0.16481),
        3: (0.79740, 0.49398, 0.87813, 0.51620)}


def match(img):  # near 1 = the bar is there, near 0 = it isn't
    r, g, b = img.resize(TEMPLATE.size, Image.BILINEAR).split()
    now = ImageChops.darker(ImageChops.darker(r, g), b)  # makes white text stand out
    try:  # compares shapes, so bright or dark backgrounds both work
        return max(statistics.correlation(now.tobytes(), t.tobytes())
                   for t in (TEMPLATE, MISSION))
    except statistics.StatisticsError:  # plain single colour
        return 0


def chat_open(number):
    l, t, r, b = BARS[number]
    left, top = round(l * sw), round(t * sh)
    shot = sct.grab({"left": left, "top": top,
                     "width": round(r * sw) - left, "height": round(b * sh) - top})
    if match(Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")) > 0.6:
        last_seen[number] = time.monotonic()
    return time.monotonic() - last_seen[number] < 0.5  # short hold stops flicker
show_top = True


def pressed(vk):
    down = bool(user32.GetAsyncKeyState(vk) & 0x8000)
    new = down and vk not in held
    held.add(vk) if down else held.discard(vk)
    return new


def path_busy():  # Tab pressed again while the chat is still moving
    return windows[3].shown


class Gamepad(ctypes.Structure):  # layout Windows uses for Xbox controllers
    _fields_ = [("packet", ctypes.c_uint32), ("buttons", ctypes.c_uint16),
                ("lt", ctypes.c_uint8), ("rt", ctypes.c_uint8),
                ("lx", ctypes.c_int16), ("ly", ctypes.c_int16),
                ("rx", ctypes.c_int16), ("ry", ctypes.c_int16)]


try:
    xinput = ctypes.windll.xinput1_4
except OSError:
    xinput = None
pads, next_scan = [], 0.0


def view_down():
    global pads, next_scan
    if xinput is None:
        return False
    state = Gamepad()
    if time.monotonic() > next_scan:  # look for controllers every 2 seconds
        pads = [i for i in range(4) if xinput.XInputGetState(i, ctypes.byref(state)) == 0]
        next_scan = time.monotonic() + 2
    return any(xinput.XInputGetState(i, ctypes.byref(state)) == 0
               and state.buttons & 0x0020 for i in pads)  # 0x0020 = View button


def tick():
    global editing, visible, show_top, tab_was_down, cover_until
    if pressed(0x79):  # F10
        root.destroy()
        return
    if pressed(0x77):  # F8
        editing = not editing
        for w in windows:
            w.click_through(not editing)
        if not editing:
            CONFIG.write_text(json.dumps(boxes))
    if pressed(0x78):  # F9
        visible = not visible
    if pressed(0x76):  # F7
        show_top = not show_top
    # Tab moves the chat, so cover both places at once if chat was just showing
    tab_down = bool(user32.GetAsyncKeyState(0x09) & 0x8000) or view_down()
    now = time.monotonic()
    if tab_down != tab_was_down and (windows[0].shown or windows[2].shown or path_busy()):
        cover_until = now + 0.6
    tab_was_down = tab_down
    moving = visible and now < cover_until
    path = windows[3]
    if moving and not path.shown:
        # one tall box from the upper spot to the lower one
        low, high = boxes[0], boxes[2]
        left, top = min(low["x"], high["x"]), min(low["y"], high["y"])
        path.box.update(
            x=left, y=top,
            w=max(low["x"] + low["w"], high["x"] + high["w"]) - left,
            h=max(low["y"] + low["h"], high["y"] + high["h"]) - top)
        path.place()
        path.win.attributes("-alpha", 0.999)  # show before any slow screen reading
        path.shown = True
        root.update_idletasks()
    for w in windows:
        if w is path:
            want = moving
        else:
            found = chat_open(w.number)
            want = visible and (w.number != 2 or show_top) and (editing or found)
            if moving and w.number != 2:
                want = False  # the tall box covers these
        if want:
            w.refresh()
        if want != w.shown:  # see-through is quicker than closing the window
            w.win.attributes("-alpha", 0.999 if want else 0.0)
            w.shown = want
    root.after(15, tick)


for w in windows:
    w.click_through(True)
tick()
root.mainloop()
