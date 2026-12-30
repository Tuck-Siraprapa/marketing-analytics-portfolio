from pathlib import Path
d=Path(__file__).resolve().parent
(d/'Control_Room.html').write_text((d/'ui.html').read_text().replace('/*CORE*/',(d/'core.js').read_text()))
