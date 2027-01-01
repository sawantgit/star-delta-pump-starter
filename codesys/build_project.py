# Creates StarDeltaPump.project: device, task, all code, the ladder and both screens. Then compiles it.
# Used with CODESYS V3.5 SP22 Patch 6. Move or rename an existing StarDeltaPump.project first.
#
# Runs inside CODESYS (Tools > Scripting > Execute Script File) or from the command line:
#   CODESYS.exe --profile="<profile name>" --noUI --runscript="<path>\build_project.py"
# The result, with every compiler message, is written to build_log.txt next to this file.
from __future__ import print_function
import io
import json
import os
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.join(HERE, "StarDeltaPump.project")
DEVICE = "CODESYS Control Win V3 x64"
TOP = "// ===== DECLARATION (top pane) ====="
BOTTOM = "// ===== IMPLEMENTATION (bottom pane) ====="
log = io.open(os.path.join(HERE, "build_log.txt"), "w", encoding="utf-8")


def say(*parts):
    line = u" ".join(u"%s" % p for p in parts)
    print(line)
    log.write(line + u"\n")
    log.flush()


def find_device():
    """Newest installed version of the simulated PLC."""
    found = [d for d in device_repository.get_all_devices(DEVICE) if d.device_info.name == DEVICE]
    if not found:
        raise Exception("Device not installed: " + DEVICE)
    return max(found, key=lambda d: [int(n) for n in d.device_id.version.split(".")]).device_id


def first(project, name):
    found = project.find(name, True)
    return found[0] if found else None


def sources(folder):
    path = os.path.join(HERE, folder)
    for name in sorted(os.listdir(path)):
        if name.endswith(".st"):
            with io.open(os.path.join(path, name), encoding="utf-8") as f:
                yield name[:-3], f.read()


def add_code(app):
    """Data types, variable lists and ST blocks, from the .st files."""
    count = 0
    for name, text in sources("DUTs"):
        kind = DutType.Structure if "END_STRUCT" in text else DutType.Enumeration
        app.create_dut(name, kind).textual_declaration.replace(text)
        count += 1
    for name, text in sources("GVLs"):
        app.create_gvl(name).textual_declaration.replace(text)
        count += 1
    for name, text in sources("POUs"):
        head, body = text.split(BOTTOM)
        head = head.replace(TOP, "").strip() + "\n"
        line = [l for l in head.splitlines() if l.startswith(("FUNCTION", "PROGRAM"))][0]
        st = ImplementationLanguages.st
        if line.startswith("FUNCTION_BLOCK"):
            pou = app.create_pou(name, PouType.FunctionBlock, language=st)
        elif line.startswith("FUNCTION"):
            pou = app.create_pou(name, PouType.Function, language=st, return_type=line.split(":")[1].strip())
        else:
            pou = app.create_pou(name, PouType.Program, language=st)
        pou.textual_declaration.replace(head)
        pou.textual_implementation.replace(body.strip() + "\n")
        count += 1
    say("objects in ST:", count)


def add_screens(project, app):
    """Both screens, from screens.json. Each element is a type and a list of property values."""
    with io.open(os.path.join(HERE, "screens.json"), encoding="utf-8") as f:
        screens = json.load(f)
    for name in sorted(screens, reverse=True):
        app.create_visualobject(name)
    for name, elements in screens.items():
        screen = first(project, name)
        screen.begin_modify()
        for e in elements:
            new = screen.visual_element_list.add_element(getattr(VisualElementType, e["type"]))
            for prop, value in e["set"].items():
                if value != "":
                    new.set_property(prop, value)
            if e.get("page"):
                show = screen.input_action_factory.create_change_shown_visualization(ChangeShownVisualizationType.Assignment, e["page"])
                new.add_input_action(show, InputActionEventType.OnMouseClick)
        screen.end_modify()
        say("screen", name, len(elements), "elements")


def build():
    if os.path.exists(PROJECT):
        raise Exception("Project exists already. Rename or move it first: " + PROJECT)
    project = projects.create(PROJECT, True)
    dev = find_device()
    say("device", DEVICE, dev.version)
    project.add("Device", dev.type, dev.id, dev.version)
    app = first(project, "Application")
    project.active_application = app

    add_code(app)
    app.import_xml(os.path.join(HERE, "ladder.xml"))
    for name in ("PRG_Permissives", "PRG_Outputs"):
        say("ladder", name, "imported" if first(project, name) else "MISSING")

    tasks = first(project, "Task Configuration") or app.create_task_configuration()
    task = first(project, "MainTask") or tasks.create_task("MainTask")
    task.kind_of_task = KindOfTask.Cyclic
    task.interval, task.priority = "t#10ms", "1"
    for i in reversed(range(len(task.pous))):
        task.pous.remove(i)
    task.pous.add("PRG_Main")
    say("task MainTask", task.interval, "calls", ", ".join("%s" % p for p in task.pous))
    libs = first(project, "Library Manager")
    libs.add_placeholder("Standard", "Standard, * (System)")          # TON, TOF, R_TRIG, CONCAT
    add_screens(project, app)
    first(project, "Device").set_simulation_mode(True)
    say("libraries", ", ".join("%s" % l.name for l in libs.references))

    project.save()
    app.generate_code()
    errors = warnings = 0
    for category in system.get_message_categories():
        for m in system.get_message_objects(category):
            kind = "%s" % m.severity
            errors += "Error" in kind
            warnings += "Warning" in kind
            if "Error" in kind or "Warning" in kind:
                say(kind, "|", m.object.get_name() if m.object else "-", "|", m.position_text or "-", "|", m.text)
    project.save()
    say("compiled:", errors, "errors,", warnings, "warnings")


try:
    build()
except Exception:
    say(traceback.format_exc())
    say("STOPPED")
log.close()
