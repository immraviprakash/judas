from pathlib import Path
root=Path(__file__).resolve().parent.parent/'data'
if (root/'running.lock').exists():(root/'stop.request').touch()
