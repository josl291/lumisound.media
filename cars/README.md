# Cars

Four cars built in Blender by code, each traced from an eight-picture reference sheet.

| file | car |
|---|---|
| `blend/wrx.blend` | blue rally sedan, bronze wheels |
| `blend/ev.blend` | white electric fastback |
| `blend/limo.blend` | dark green limousine, tan interior |
| `blend/muscle.blend` | red widebody muscle sedan |

- `sheets/` has the finished pictures, laid out like the reference sheets.
- `spec_*.py` holds the traced shapes and colours of one car. `carkit/` is the shared code.

## Build again
Needs Python 3.13.

    pip install bpy shapely scipy triangle opencv-python-headless
    SAVE=1 python build.py wrx f34,r34,side,top,head,wheel,tail 1.15 36
    python build.py wrx under 1.15 36
    python sheet.py wrx

The arguments are the car, the views, the picture size and the samples per pixel. For a quick look use `0.5 6`.
Render `under` in its own run, because it uses different studio lights.
`python check_bolts.py wrx` measures every underside bolt against the plate above it.
