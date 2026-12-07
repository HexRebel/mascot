"""Adds Chatter (talk: thinking), Snooze (sleep) and NewMessage (answered) to a converted Robo .wlshm,
eleven things it does now and then on the floor (Hologram, Tinker, OpenChest, Giggle, Wink,
Meditate, Wave, Shades, Hearts, Wonder, Binoculars), what it does while a tool runs (Todo, Reminder, Weather, Files, Image, Search, Shell, Sleepy, System,
Machine), Unsure (a system tool found nothing to go on), Done (a todo is done), Failed (an answer failed), Alarm
(a reminder that is due), Dismissed (sent away: a tear), EasterEgg (tapped quickly many times), Power (checking how the CPU runs), FullPower
(it runs on performance), Cold (the weather feels freezing), Rain, Snow and Warm (the weather), Love (thanks or a compliment), Woken (woken up: grumpy) and Appear (summoned: peeks out of a hole),
makes it hover (Walk/Run/Dash/Creep lean in the glide, bobbing 1, 2, 3, 2), Quiet (switched off), no pulling
itself up, look straight ahead when it stands still (60) and dangle whenever it is held up. Its personality
(prompt.md) is not in the pack: an import leaves a pack's prompt.md out, so the README copies it in afterwards"""
import io
import json
import os
import sys
import tarfile

src, dst = sys.argv[1], sys.argv[2]


def frame(n, duration, readable=False):
    """readable: also facing right it shows this image as it is, not mirrored (text: NEW, the "z", "?", ERROR)"""
    return {"type": "Frame", "image": f"shime{n}.qoi", "image_right": f"shime{n}.qoi" if readable else None,
            "image_anchor_x": 64,
            "image_anchor_y": 128, "velocity_x": 0, "velocity_y": 0, "duration": duration}


def action(name, kind, frames):
    return {"type": kind, "name": name,
            "content": [{"type": "Animation", "condition": None, "frames": frames, "hotspots": [],
                         "frame_count": len(frames), "hotspots_count": 0}],
            "content_count": 1, "local_variables": {}, "local_variables_count": 0, "embedded_type": None,
            "loop": False, "condition": None, "border_type": "Floor"}


with open(src, "rb") as f:
    header = f.read(512)
    source = tarfile.open(fileobj=io.BytesIO(f.read()), mode="r:*")

actions = json.load(source.extractfile("actions.json"))
actions += [
    # While it answers: thinks, bobbing slowly, and now and then another way of thinking
    action("Chatter", "Animate", [frame(63, 20), frame(68, 20), frame(63, 20), frame(68, 20),
                                  frame(70, 40), frame(63, 20), frame(68, 20), frame(79, 40)]),
    # Breathing: the "z" rises and sinks
    action("Snooze", "Stay", [frame(47, 40, True), frame(56, 40, True)]),
    action("NewMessage", "Animate", [frame(48, 10, True), frame(57, 10, True)]),
    # A reminder is due: the "!" bulb, standing still (see "alarm" in mascot_chat_doing())
    action("Alarm", "Animate", [frame(88, 100)]),
    # Asleep for a while (Quiet): switched off, grey (see mascot_sleep())
    action("SwitchedOff", "Stay", [frame(86, 250)]),
]
# Sent away: a tear, about 1.5 s, then it is gone. mascotd plays an action named Dismissed (Embedded, Dispose)
# before it removes a mascot (ALLOW_DISMISS_ANIMATIONS, on by default)
sad = action("Dismissed", "Embedded", [frame(87, 38)])
sad.update(embedded_type="Dispose", border_type="Any")
actions.append(sad)
# It leans in the glide, bobbing; creeping too (else it blinked between the glide and the sleepy rest, 20/21)
bob = {"Walk": [1, 2, 3, 2], "Run": [1, 2, 3, 2], "Dash": [1, 2, 3, 2], "Creep": [1, 2, 3, 2]}
for a in actions:
    if a["name"] == "Stand" and a["content"] and "frames" in a["content"][0]:
        for f in a["content"][0]["frames"]:
            if f["image"] == "shime1.qoi":
                f["image"] = "shime60.qoi"  # standing still: looking straight ahead
    # Held up: always dangling (held still too), never the standing image
    if a["name"] in ("Pinched", "Resisting"):
        for part in a["content"] or []:
            for f in part.get("frames", []):
                if f["image"] in ("shime1.qoi", "shime60.qoi"):
                    f["image"] = "shime90.qoi"  # hanging straight down; 5-10 swing
    if a["name"] in bob and a["content"] and "frames" in a["content"][0]:
        for i, f in enumerate(a["content"][0]["frames"]):
            f["image"] = f"shime{bob[a['name']][i % 4]}.qoi"
    # Landed: dizzy, then grumpy, long enough to be seen (4 ticks each was a third of a second)
    if a["name"] == "Bouncing" and a["content"] and "frames" in a["content"][0]:
        for f in a["content"][0]["frames"]:
            f["duration"] = {"shime18.qoi": 13, "shime19.qoi": 25}.get(f["image"], f["duration"])
# Things it does now and then on the floor
FUN = {"Hologram": 64, "Tinker": 65, "OpenChest": 67, "Giggle": 74, "Wink": 81, "Meditate": 72,
       "Wave": 96, "Shades": 97, "Hearts": 98, "Wonder": 101, "Binoculars": 102}
LONGER = {"Meditate": 300,  # ticks (a pose is 100, about 4 s): a meditation takes a while
          "PeekOut": 38,  # out of the hole, about 1.5 s (the user's choice)
          "Grumpy": 50}  # woken up, about 2 s: grumpy, not sulking
# Singing (73) only while music plays: experimental, not yet (Mascot has to see that music plays, MPRIS)
# Poses only for a tool
POSES = {"Globe": 69, "Gears": 71, "Salute": 80, "Puzzled": 89, "Delighted": 91, "Inspect": 92, "Broken": 94,  # the magnifying glass (78): kept for later
         "Egg": 95, "Scan": 99, "Charged": 100, "Shiver": 103, "PeekOut": 104, "Umbrella": 105, "Snowy": 106, "Fanning": 107,
         "Notepad": 66,  # only for the todo list (the user's choice, 26 Oct: not while it walks around)
         "Blush": 83, "Grumpy": 19}  # 19: grumpy as when it lands (the user's choice over 77)
READABLE = {89, 94, 100}  # the "?", "ERROR" and "FULL POWER": not mirrored facing right
actions += [action(name, "Animate", [frame(n, LONGER.get(name, 100), n in READABLE)])
            for name, n in {**FUN, **POSES}.items()]
behaviors = json.load(source.extractfile("behaviors.json"))
defs = behaviors["definitions"]
floor = next(d for d in defs if d["name"] == "___CONDITION_0")  # on the floor: StandUp, SitDown...
at = defs.index(floor)


def behavior(name, action, frequency, hidden):
    defs.insert(at, {"name": name, "action": action, "next_behavior_list": [], "next_behavior_list_count": 0,
                     "hidden": hidden, "condition": None, "is_conditioner": False,
                     "next_behavior_list_add": True, "frequency": frequency})


for name in FUN:
    behavior(name, name, 25, False)
    floor["next_behavior_list"].append({"name": name, "frequency": 25})
floor["next_behavior_list_count"] = len(floor["next_behavior_list"])
# While a tool runs for its answer, it shows what it does (see mascot_chat_doing())
TOOLS = {"Todo": "Notepad", "Reminder": "Salute", "Weather": "Globe", "Files": "Hologram", "Image": "Hologram",
         "Search": "Hologram", "Shell": "Gears", "Sleepy": "Meditate", "System": "OpenChest", "Machine": "Inspect",
         "Power": "Scan", "FullPower": "Charged", "Cold": "Shiver", "Rain": "Umbrella", "Snow": "Snowy", "Warm": "Fanning", "Appear": "PeekOut", "Love": "Blush",
         "Woken": "Grumpy",  # woken up (see mascot_sleep())
         "Unsure": "Puzzled", "Done": "Delighted", "Failed": "Broken", "Alarm": "Alarm", "Quiet": "SwitchedOff",
         "EasterEgg": "Egg"}  # tapped quickly many times (see chat_easter_egg())
for name, act in TOOLS.items():
    behavior(name, act, 0, True)
# Pulling itself up: Robo has no images for it, so the glide jumped aside (anchors 96, 32) and shot off 60 px,
# then fell, dizzy. mascotd picks by the frequency in the list that names it, not the definition's
for d in defs:
    if d["name"] == "PullUpShimeji":
        d["frequency"] = 0
    for ref in d["next_behavior_list"]:
        if ref["name"] == "PullUpShimeji":
            ref["frequency"] = 0
manifest = json.load(source.extractfile("manifest.json"))
manifest["description"] = "Robo, Mascot's own mascot: a small hovering robot. Made with Google Gemini from a text prompt; CC0."
manifest["artist"] = "HexRebel (made with Google Gemini)"
patched = {"actions.json": json.dumps(actions).encode(), "manifest.json": json.dumps(manifest).encode(),
           "behaviors.json": json.dumps(behaviors).encode()}
with open(dst, "wb") as out:
    out.write(header)
    with tarfile.open(fileobj=out, mode="w") as tar:
        for member in source.getmembers():
            if member.name in patched:
                member.size = len(patched[member.name])
                tar.addfile(member, io.BytesIO(patched[member.name]))
            else:
                tar.addfile(member, source.extractfile(member) if member.isfile() else None)
