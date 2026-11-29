from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


root = Path(__file__).resolve().parent
source = root / "addon"
version_line = next(line for line in (source / "manifest.ini").read_text(encoding="utf-8").splitlines()
                    if line.startswith("version = "))
version = version_line.split("=", 1)[1].strip().strip('"')
destination = root / "Installfiles" / f"asusRouterAccess-{version}.nvda-addon"
destination.parent.mkdir(exist_ok=True)
paths = sorted(path for path in source.rglob("*") if path.is_file() and "__pycache__" not in path.parts)
with ZipFile(destination, "w", compression=ZIP_DEFLATED) as package:
    for path in paths:
        package.write(path, path.relative_to(source).as_posix())
print(destination)
