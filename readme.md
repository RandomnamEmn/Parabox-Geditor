# To use:
- Download the installer from the releases page (or build it yourself, see below)
- Run the installer
- Launch the program from the start menu shortcut the installer creates for you
- If the main SDL2 launch doesn't work, try the GLFW one instead
- If they both don't work, send me the log file from appdata/roaming
# To build:
- Install [Pynsist](https://pynsist.readthedocs.io/en/latest/index.html)
- Build the imgui wheel for your Python version first (see "To develop on Python 3.14.7" below) and drop `imgui-1.4.1-cp314-cp314-win_amd64.whl` next to `build.ini`
- Run `pynsist build.ini`
- Output goes in `build/nsis/Zygans_Parabox_Editor_`(version)`.exe`

# To develop:
- Python 3.14.7 (Python 3.10 works too)
- `pip install -r requirements.txt` - on 3.14.7 this also builds imgui from the bundled patched source in `pyimgui-py314-src/`; on 3.10 install a matching imgui 1.4.1 wheel from https://github.com/sudo-jade/pyimgui/releases instead
- Run `python sdl2_start.py` (or `python glfw_start.py` as the fallback)