# IDP-M209
Link to [Moodle page](https://www.vle.cam.ac.uk/course/view.php?id=163282#section-0).

## Pre-requisites
Clone the repository. From your terminal, type:
```bash
cd myFolder
git clone https://github.com/ichasepigeons/partiB-IDP-M209.git
```
partiB-IDP-M209 should appear under myFolder.

## How to contribute
Make sure you `git pull` beforehand to avoid merge conflict if someone else is working together.

Make your changes locally, then:
```bash
git add file1 file2 file3
git commit -m "Commit title" -m "Commit description"
git push origin main
```

The current project workflow is to synchronise, edit, check, commit and push directly on `main`, as requested on 12 November 2026; do not create a separate worktree, development branch or pull request by default. Preserve other contributors' local changes when synchronising.

Mechanical and Electronics team push to main for sharing any KICAD and CAD files.

Please keep / append to the directory structure reasonably:
```yaml
partib-idp-m209/
└── electrical/
    └── ...
└── mechanical/
    └── CAD/            # SolidWorks file
    └── STLs/           # .stl export files
        └── gcodes/     # sliced 3D print files
    └── DXF             # .dxf export files
└── software/
    └── ...
└── ...
```

## Current software

[Codes/main.py](Codes/main.py) runs the `state-machine` branch's line-test route for the new chassis, using `motor.py`, `pid.py` and `state.py`. Upload all four files together. See [the controller guide and wiring](Codes/README.md) and [software modules and validation boundaries](docs/Codes.md). The former software CI workflow was removed on 12 November; source changes and desktop simulations do not establish Pico hardware acceptance.

## Documentations
Recommended structure:
```
docs/
└── Software/
    └── motor.md
    └── sensor.md
    └── linefollowing.md
    └── ...
└── Mechanical/
    └── CAD.md
└── Electronics/
    └── schematic.md
    └── ...
```
See [moodle page](https://www.vle.cam.ac.uk/mod/page/view.php?id=10954231) for the documentation requirements.

## Important Dates
- 16/11 Mon: Line following test
- 23/11 Mon: Grab test
- 26/11 Thurs: First competition
- 02/12 Weds: Final competition

Coursework deadlines:
- 17/11 Tues: Peer assessment 1
- 01/12 Tues: Final presentation
- 07/12 Mon: Technical documentations, peer assessment 2
---