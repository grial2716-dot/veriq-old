"""Makes the Microsoft Store package of VERIQ (VERIQ.msix) out of a finished VERIQ, the way the setup puts it on a PC.

    python -B make_store.py VERIQ_FOLDER LLAMA_FOLDER WORK_FOLDER identity.json [--tools=FOLDER with makeappx.exe and makepri.exe] [--no-pack]

VERIQ_FOLDER holds app, python and tools. LLAMA_FOLDER holds llama-server.exe. Both are only read. In the package some things are different,
because a package can't write into itself and may not bring new program code later: see CHANGES. Every change must fit exactly once, or it stops.
identity.json has the three names that Microsoft gives in Partner Center, page "Product identity". The Store signs the package itself."""
import hashlib
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
NET = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319"
META = Path(os.environ["WINDIR"]) / "System32/WinMetadata"
REPAIR = "Open the Start menu, click VERIQ with the right mouse button, then App settings, then Repair"
ESPEAK = ("https://files.pythonhosted.org/packages/9d/ed/a3d872fbad4f3a3f3db0e8c31768ab14e77cd77306de16b8b20b1e1df7ea/espeakng_loader-0.2.4-py3-none-win_amd64.whl",
          "41f1e08ac9deda2efd1ea9de0b81dab9f5ae3c4b24284f76533d0a7b1dd7abd7",
          ("espeak-ng.dll", "espeak-ng-data/phontab", "espeak-ng-data/phonindex", "espeak-ng-data/phondata", "espeak-ng-data/intonations", "espeak-ng-data/en_dict",
           "espeak-ng-data/lang/gmw/en", "espeak-ng-data/lang/gmw/en-US"))
LEFT_OUT = {"unins000.exe", "unins000.dat", "unins000.msg"}

CHANGES = {
    # "Start with Windows": in a package the registry does not count, Windows has a switch of its own for it. VERIQ.exe reads and sets it
    "desk.py": [
        ('''def starts_with_windows():
    try:
''', '''_boot = {"on": None, "at": 0.0}


def _switch(what):
    said = subprocess.run([str(HERE.parent / "VERIQ.exe"), "--boot", what], stdin=subprocess.DEVNULL, timeout=60).returncode
    _boot.update(on=said in (1, 3), at=time.monotonic())
    return said


def starts_with_windows():
    """The page asks this all the time, so Windows is only asked once a minute, and nobody waits for it."""
    try:
        if _boot["on"] is None:
            _switch("state")
        elif time.monotonic() - _boot["at"] > 60:
            _boot["at"] = time.monotonic()
            threading.Thread(target=_switch, args=("state",), daemon=True, name="start with Windows").start()
    except (OSError, subprocess.SubprocessError):
        _boot.update(on=bool(_boot["on"]), at=time.monotonic())
    return bool(_boot["on"])


def set_start_with_windows(on):
    if on and _switch("on") not in (1, 3):
        raise ValueError("Windows does not let VERIQ switch this on. Open the Start menu, type startup apps, press Enter and switch VERIQ on there.")
    if not on and _switch("off") == 3:
        raise ValueError("This PC belongs to a company or a school that has switched this on for everybody.")


def _old_starts_with_windows():
    try:
'''),
        ("def set_start_with_windows(on):\n    with winreg", "def _old_set_start_with_windows(on):\n    with winreg"),
        ('''goes along. One that starts another copy stays."""
''', '''goes along. One that starts another copy stays."""
    return  # not in a package
'''),
        ('"stripe": "https://dashboard.stripe.com/apikeys"}', '"stripe": "https://dashboard.stripe.com/apikeys", "report_ai": "mailto:HELPMAIL?subject=Bad%20AI%20answer%20in%20VERIQ"}'),
    ],
    # the AI program lies in the package
    "brain.py": [('SERVER = core.DATA / "ai" / "llama" / "llama-server.exe"', 'SERVER = Path(__file__).resolve().parent.parent / "llama" / "llama-server.exe"')],
    "kit.py": [
        ('PROGRAM = AI / "llama" / "llama-server.exe"', 'PROGRAM = Path(__file__).resolve().parent.parent / "llama" / "llama-server.exe"'),
        # NVIDIA's files are program code, and the Store does not want an app that brings code later
        ('''    if thing == "speech":
        if not found:''', '''    if thing == "speech":
        return "The version from the Microsoft Store works without these files."
        if not found:'''),
        ("Open the newest VERIQ Setup once more, it brings it.", REPAIR + "."),
        ("Look for a newer version of VERIQ.", "Look for an update of VERIQ in the Microsoft Store."),
    ],
    # newer download tools come with an update from the Store, never by themselves
    "app.pyw": [
        ("        fresh.begin()\n", ""),
        # the one from the website uses the same clips and settings, so only one of the two can be open
        ('def main():\n', '''def old_copy():
    """Is the VERIQ from the website still on this PC too?"""
    import winreg
    try:
        winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{6C0E5B0A-93C4-4C57-9A43-5B1D7E2F8A16}_is1").Close()
        return True
    except OSError:
        return False


def main():
'''),
        ("            one.call()\n", '''            if old_copy():
                message("The older VERIQ from the website is still on this PC too, and only one of the two can be open.\\n\\nTo keep the one from the Microsoft Store: close VERIQ, open the Start menu, "
                        "type appwiz.cpl, press Enter, click VERIQ and press Uninstall. Your clips, settings and logins stay.")
            one.call()
'''),
        ("Open VERIQ Setup once more, it puts everything back. If it happens again, your virus scanner may be taking \"", REPAIR + ". If it happens again, your virus scanner may be taking \""),
        ("did not start. Open VERIQ Setup once more, it puts everything back. Your clips", "did not start. " + REPAIR + ". Your clips"),
    ],
    "core.py": [
        ("Close VERIQ and open VERIQ Setup once more: \"\n                          \"it puts the part back, and your clips stay.", "Close VERIQ. " + REPAIR + ". \"\n                          \"Your clips stay."),
        ('Add pythonw.exe, python.exe and ffmpeg.exe from the folder "', 'Press Add an allowed app, then Recently blocked apps, and pick pythonw.exe, python.exe and ffmpeg.exe there. "'),
        ('f"{Path(sys.executable).parent} and start VERIQ again.', 'f"Then start VERIQ again. After an update of VERIQ you may have to do this once more.'),
        ("VERIQ looks for a newer download tool by itself, so try again in an hour, or tomorrow.", "Look for an update of VERIQ in the Microsoft Store, or try again tomorrow."),
    ],
    # a package has its own button in the taskbar
    "window.py": [('        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("StreamClipper.App")   # own button and icon in the taskbar\n', "")],
    # only the download tools in the package count, not newer ones that a VERIQ from the website has fetched
    "secure.py": [("""    import json
    place =""", """    return ""  # not in a package
    import json
    place =""")],
    # the part that turns words into sounds is program code, so it lies in the package. Only the voice itself is fetched
    "speak.py": [
        ('def folder():\n', 'ESPEAK = Path(__file__).resolve().parent.parent / "espeak"\n\n\ndef folder():\n'),
        ("""    "espeak.zip": ("https://files.pythonhosted.org/packages/9d/ed/a3d872fbad4f3a3f3db0e8c31768ab14e77cd77306de16b8b20b1e1df7ea/"
                   "espeakng_loader-0.2.4-py3-none-win_amd64.whl", 9437292, "41f1e08ac9deda2efd1ea9de0b81dab9f5ae3c4b24284f76533d0a7b1dd7abd7"),
""", ""),
        ('        _size(place / "espeak" / name) == size for name, (size, _) in PARTS.items())\n\n\ndef mend', '        _size(ESPEAK / name) == size for name, (size, _) in PARTS.items())\n\n\ndef mend'),
        ("""    wrong += [path for path, (size, crc) in ((place / "espeak" / name, about) for name, about in PARTS.items()) if _size(path) == size and zlib.crc32(path.read_bytes()) != crc]
""", ""),
        ('    unpacked = all(_size(place / "espeak" / name) == size for name, (size, _) in PARTS.items())\n', '    unpacked = True\n'),
        ('ctypes.CDLL(str(self.place / "espeak" / "espeak-ng.dll"))', 'ctypes.CDLL(str(ESPEAK / "espeak-ng.dll"))'),
        ('os.chdir(self.place / "espeak")', 'os.chdir(ESPEAK)'),
    ],
    # Windows has a microphone switch of its own for each program from the Store
    "voice.py": [
        ('def forbidden():\n', """def _family():
    size, name = wintypes.UINT(256), ctypes.create_unicode_buffer(256)
    return "NonPackaged" if ctypes.windll.kernel32.GetCurrentPackageFamilyName(ctypes.byref(size), name) else name.value


def forbidden():
"""),
        ('top + r"\\NonPackaged"', 'top + "\\\\" + _family()'),
        (r'switch on \"Microphone access\" and \"Let desktop apps access your microphone\".', r'switch on \"Microphone access\", \"Let apps access your microphone\" and VERIQ in the list below them.'),
    ],
    "news.py": [("The caption tool, the AI and the files for your graphics card come with one button.", "The caption tool and the AI come with one button.")],
    # the card on the Dashboard hides itself when one of its parts can't be had
    "page/more/first.js": [
        ("const two = ['speech', 'helper'].map(thing)", "const two = [thing('helper')]"),
        ("With one more part, the AI helper, the best moments are picked by an AI that reads all that is said.", "With one more part, the AI helper, an AI on this PC writes the text on your clips and helps the autopilot choose."),
    ],
    # the Store wants a way to report what an AI has written
    "page/app.js": [("""        toast('The answer is copied.');
      }) : null, ui.notes""", """        toast('The answer is copied.');
      }) : null, message.content ? quietButton('Report', () => {
        backend.copyText(message.content);
        run('open_page', {name: 'report_ai'});
        toast('The answer is copied. Paste it into a mail to HELPMAIL.');
      }) : null, ui.notes""")],
    "HELP.md": [
        ("(the caption tool, the AI, files for the graphics card), to look once a day at pypi.org for newer download tools, to post", "(the caption tool, the AI, the AI voice), to post"),
        ("switch on **Microphone access** and **Let desktop apps access your microphone**.", "switch on **Microphone access**, **Let apps access your microphone** and **VERIQ** in the list below them."),
        ("Get VERIQ there from veriqclipz.pages.dev and log in", "Get VERIQ there from the Microsoft Store and log in"),
        ("(about 105 MB)", "(about 95 MB)"),
        ("## My VERIQ account: log in, log out, username, password, tokens\n", """## Remove VERIQ from this PC
<!-- also: uninstall, delete the app, get rid of, take off, free space, give the pc away, sell the pc -->
- Open the Start menu, click VERIQ with the right mouse button, then **Uninstall**.
- Your clips stay in the folder Clips in your Videos. Your settings, logins and the extra parts (up to 5 GB) stay in the folder `.clipper` in your user folder.
- Don't want them any more? Open the Start menu, type %userprofile%, press Enter and delete the folder `.clipper`.
- Giving this PC away? First open VERIQ and unlink YouTube and TikTok, then do all of the above.

## My VERIQ account: log in, log out, username, password, tokens
"""),
        ("- **Files for the graphics card**, about 550 MB:", "- **Files for the graphics card**, about 550 MB, not in the version from the Microsoft Store:"),
        ("Then open VERIQ Setup once more, it puts the part back.", REPAIR + "."),
    ],
}

MANIFEST = """<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:desktop="http://schemas.microsoft.com/appx/manifest/desktop/windows10"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap desktop rescap">
  <Identity Name="{name}" Publisher="{publisher}" Version="{version}" ProcessorArchitecture="x64" />
  <Properties>
    <DisplayName>{shown}</DisplayName>
    <PublisherDisplayName>{maker}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.17763.0" MaxVersionTested="10.0.26100.0" />
  </Dependencies>
  <Resources>
    <Resource Language="en-us" />
  </Resources>
  <Applications>
    <Application Id="VERIQ" Executable="VERIQ.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="{shown}" Description="Finds the best moments of your streams and makes clips of them" BackgroundColor="#17142A"
                          Square150x150Logo="Assets\\Square150x150Logo.png" Square44x44Logo="Assets\\Square44x44Logo.png">
        <uap:DefaultTile Wide310x150Logo="Assets\\Wide310x150Logo.png" ShortName="VERIQ" />
      </uap:VisualElements>
      <Extensions>
        <desktop:Extension Category="windows.startupTask" Executable="VERIQ Autopilot.exe" EntryPoint="Windows.FullTrustApplication">
          <desktop:StartupTask TaskId="VeriqAutopilot" Enabled="false" DisplayName="{shown}" />
        </desktop:Extension>
      </Extensions>
    </Application>
  </Applications>
  <Capabilities>
    <Capability Name="internetClient" />
    <rescap:Capability Name="runFullTrust" />
    <DeviceCapability Name="microphone" />
  </Capabilities>
</Package>
"""


def stop(text):
    raise SystemExit(f"NOT BUILT: {text}")


def change(text, name, mail):
    for old, new in CHANGES[name]:
        new = new.replace("HELPMAIL", mail)
        if text.count(old) != 1:
            stop(f"{name}: this is there {text.count(old)} times instead of once: {old[:90]!r}")
        text = text.replace(old, new)
    return text


def logo(width, height, share, back=None):
    """The five bars of VERIQ, drawn new in every size. share: how much of the height they take."""
    many = 8
    picture = Image.new("RGBA", (width * many, height * many), back or (0, 0, 0, 0))
    pen, unit = ImageDraw.Draw(picture), height * many * share / 471  # 471: from the left edge of the first bar to the right edge of the last one
    left, top = width * many / 2 - 471 / 2 * unit, height * many / 2 - 429 / 2 * unit
    for x, y, tall, colour in ((0, 0, 193, "#8F6CFF"), (101.5, 86, 214, "#8F6CFF"), (203, 193, 236, "#56CDEF"), (305, 86, 214, "#8F6CFF"), (407, 0, 193, "#8F6CFF")):
        pen.rounded_rectangle((left + x * unit, top + y * unit, left + (x + 64) * unit, top + (y + tall) * unit), radius=32 * unit, fill=colour)
    return picture.resize((width, height), Image.LANCZOS)


def pictures(folder):
    folder.mkdir(parents=True)
    dark = (0x17, 0x14, 0x2A, 255)
    for name, width, height, share in (("StoreLogo", 50, 50, .72), ("Square150x150Logo", 150, 150, .5), ("Square44x44Logo", 44, 44, .72), ("Wide310x150Logo", 310, 150, .5)):
        for scale in (100, 200, 400):
            logo(width * scale // 100, height * scale // 100, share, dark).save(folder / f"{name}.scale-{scale}.png")
    for size in (16, 20, 24, 32, 40, 48, 64, 256):  # the taskbar and the Start menu take these
        logo(size, size, .96).save(folder / f"Square44x44Logo.targetsize-{size}.png")
        logo(size, size, .96).save(folder / f"Square44x44Logo.targetsize-{size}_altform-unplated.png")
        logo(size, size, .96).save(folder / f"Square44x44Logo.targetsize-{size}_altform-lightunplated.png")


def run(*words, **more):
    done = subprocess.run([str(w) for w in words], capture_output=True, text=True, errors="replace", creationflags=0x4000, **more)  # below normal
    if done.returncode:
        stop(f"{Path(str(words[0])).name}: {(done.stdout + done.stderr).strip()[-1500:]}")
    return done.stdout


def lay(source, target):
    """The same file under a second name costs no space and no time. On another disk it is copied."""
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(source, target)
    except OSError:
        shutil.copy2(source, target)


def main():
    words, flags = [w for w in sys.argv[1:] if not w.startswith("--")], [w for w in sys.argv[1:] if w.startswith("--")]
    if len(words) != 4:
        stop(__doc__)
    veriq, llama, work = (Path(w).resolve() for w in words[:3])
    who = json.loads(Path(words[3]).read_text(encoding="utf-8-sig"))
    tools = next((Path(f[8:]).resolve() for f in flags if f.startswith("--tools=")), HERE.parent / "tools")
    for needed in (veriq / "app/app.pyw", veriq / "python/pythonw.exe", veriq / "tools/deno.exe", llama / "llama-server.exe", tools / "makeappx.exe", tools / "makepri.exe"):
        if not needed.exists():
            stop(f"{needed} is missing")
    number = int(re.search(r"^VERSION = (\d+)", (veriq / "app/news.py").read_text(encoding="utf-8"), re.M).group(1))
    version = f"{number}.{int(who.get('again', 0))}.0.0"  # the Store wants a higher number for every package, and a 0 at the end
    box = work / "box"
    if box.exists():
        if not (box / "AppxManifest.xml").exists() and any(box.iterdir()):
            stop(f"{box} is there and it is not one of mine")
        shutil.rmtree(box)
    box.mkdir(parents=True)

    left = set(CHANGES)
    for part in ("app", "python", "tools"):
        for file in (veriq / part).rglob("*"):
            inside = file.relative_to(veriq)
            if file.is_file() and file.name not in LEFT_OUT and not (part == "app" and "__pycache__" in inside.parts):
                name = inside.relative_to("app").as_posix() if part == "app" else ""
                if name in CHANGES:
                    left.discard(name)
                    (box / inside).parent.mkdir(parents=True, exist_ok=True)
                    (box / inside).write_text(change(file.read_text(encoding="utf-8"), name, who["mail"]), encoding="utf-8", newline="\n")
                else:
                    lay(file, box / inside)
    if left:
        stop(f"these files are not there any more: {left}")
    free = (veriq / "Free parts.txt").read_text(encoding="utf-8-sig")
    if free.count("(VERIQ gets it with the voice)") != 1:
        stop("Free parts.txt has other words for espeak-ng")
    (box / "Free parts.txt").write_text(free.replace("(VERIQ gets it with the voice)", "(it comes with this program, its licence is the GPL 3 in the folder tools)"), encoding="utf-8")
    voice = HERE / "espeak.zip" if (HERE / "espeak.zip").exists() else HERE.parent / "espeak/espeak.zip"
    if not voice.exists() or hashlib.sha256(voice.read_bytes()).hexdigest() != ESPEAK[1]:
        voice = work / "espeak.zip"
        run("curl.exe", "-4", "-s", "-f", "-L", "--retry", "5", "--retry-all-errors", "-o", voice, ESPEAK[0])
        if hashlib.sha256(voice.read_bytes()).hexdigest() != ESPEAK[1]:
            stop("the part of the AI voice did not arrive whole")
    with zipfile.ZipFile(voice) as packed:
        for name in ESPEAK[2]:
            (box / "espeak" / name).parent.mkdir(parents=True, exist_ok=True)
            (box / "espeak" / name).write_bytes(packed.read("espeakng_loader/" + name))
    for file in llama.rglob("*"):
        if file.is_file():
            lay(file, box / "llama" / file.relative_to(llama))
    for file in (box / "app").glob("*.py"):  # Windows does not let Python keep these in the package later
        py_compile.compile(str(file), doraise=True, dfile=f"app\\{file.name}", invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
    compile((box / "app/app.pyw").read_text(encoding="utf-8"), "app.pyw", "exec")

    for name in ("VERIQ", "VERIQ Autopilot"):
        run(NET / "csc.exe", "/nologo", "/target:winexe", "/platform:x64", "/optimize+", f"/out:{box / (name + '.exe')}", f"/win32icon:{veriq / 'app/icon.ico'}", f"/win32manifest:{HERE / 'Start.manifest'}",
            f"/r:{META / 'Windows.ApplicationModel.winmd'}", f"/r:{META / 'Windows.Foundation.winmd'}", f"/r:{NET / 'System.Runtime.dll'}", HERE / "Start.cs")
    pictures(box / "Assets")
    (box / "AppxManifest.xml").write_text(MANIFEST.format(version=version, **{k: escape(str(who[k]), {'"': "&quot;"}) for k in ("name", "publisher", "maker", "shown")}), encoding="utf-8")
    # the list of the pictures. It is made in a folder that holds nothing but them
    small = work / "small"
    shutil.rmtree(small, ignore_errors=True)
    shutil.copytree(box / "Assets", small / "Assets")
    shutil.copy2(box / "AppxManifest.xml", small)
    run(tools / "makepri.exe", "createconfig", "/cf", work / "pri.xml", "/dq", "en-US", "/o")
    # no pictures in packages of their own: everything in the one file
    settings = (work / "pri.xml").read_text(encoding="utf-8-sig")
    (work / "pri.xml").write_text(re.sub(r"<packaging>.*?</packaging>", "", settings, flags=re.S), encoding="utf-8")
    run(tools / "makepri.exe", "new", "/pr", small, "/cf", work / "pri.xml", "/mn", small / "AppxManifest.xml", "/of", box / "resources.pri", "/o")
    size = sum(f.stat().st_size for f in box.rglob("*") if f.is_file())
    print(f"the box: version {version}, {size / 1e6:.0f} MB, {sum(f.is_file() for f in box.rglob('*'))} files", flush=True)
    if "--no-pack" in flags:
        return
    run(tools / "makeappx.exe", "pack", "/o", "/h", "SHA256", "/d", box, "/p", work / "VERIQ.msix")
    print(f"DONE: {work / 'VERIQ.msix'}, {(work / 'VERIQ.msix').stat().st_size} bytes", flush=True)


main()
