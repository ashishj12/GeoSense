"""Report package metadata from the two pinned ecosystems."""

import json
from collections import defaultdict
from importlib.metadata import distribution
from pathlib import Path

entries = defaultdict(list)
fallback = {
    "arrow": "Apache-2.0",
    "colorama": "BSD",
    "isoduration": "ISC",
    "scipy": "BSD-3-Clause plus bundled notices",
    "reportlab": "BSD (see license.txt)",
}
for spec in [
    *Path("requirements/runtime.txt").read_text().splitlines(),
    *Path("requirements/dev.txt").read_text().splitlines(),
]:
    if spec.startswith("-r "):
        continue
    name, version = spec.split("==")
    d = distribution(name)
    if version != d.version:
        raise ValueError(name)
    license_name = fallback.get(
        name, d.metadata.get("License-Expression") or d.metadata.get("License")
    )
    entries["Python", license_name].append(spec)

for path, pkg in json.loads(Path("frontend/package-lock.json").read_text())["packages"].items():
    if not path:
        continue
    entries["npm", pkg.get("license")].append(
        path.split("node_modules/")[-1] + "@" + pkg["version"]
    )
with Path("docs/LIBRARIES.md").open("w", encoding="utf8") as f:
    print(
        "# Package licences\n\nFrom distribution metadata, including test, build and platform-specific dependencies. See upstream distributions for notices covering bundled components.\n",
        file=f,
    )
    for (kind, lic), names in entries.items():
        if not lic:
            raise ValueError(names)
        print("##", kind, "/", lic, "\n\n" + ", ".join(names) + "\n", file=f)
