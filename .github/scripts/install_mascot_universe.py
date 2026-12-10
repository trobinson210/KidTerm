#!/usr/bin/env python3
"""Install the versioned Mascot Universe assets into the extracted KidTerm app."""
from pathlib import Path
import shutil

repo = Path(".")
source = repo / "MascotUniverse"
root = Path("_kidterm_source")
view_source = source / "ios" / "MascotUniverseView.swift"
if not view_source.is_file():
    raise SystemExit("MascotUniverseView.swift is missing; refusing a partial integration.")
if not (root / "Views.swift").is_file():
    raise SystemExit("Views.swift is missing from the source ZIP; cannot safely add the Mascots tab.")

# Swift source is placed at the project root, matching the existing XcodeGen source layout.
shutil.copy2(view_source, root / "MascotUniverseView.swift")

# Keep canonical profile and Python routing assets in the app resource bundle.
resource_root = root / "Resources" / "MascotUniverse"
resource_root.mkdir(parents=True, exist_ok=True)
shutil.copy2(source / "profiles" / "characters.json", resource_root / "characters.json")
shutil.copy2(source / "core" / "mascot_engine.py", resource_root / "mascot_engine.py")
shutil.copy2(source / "schemas" / "mascot-event.schema.json", resource_root / "mascot-event.schema.json")

views = root / "Views.swift"
text = views.read_text(encoding="utf-8")
tab = '''            NavigationStack { MascotUniverseView() }
                .tabItem { Label("Mascots", systemImage: "sparkles") }
'''
if "MascotUniverseView()" not in text:
    anchor = "TabView {"
    if anchor not in text:
        raise SystemExit("No root TabView found in Views.swift; refusing to guess an insertion point.")
    text = text.replace(anchor, anchor + "\n" + tab, 1)
    views.write_text(text, encoding="utf-8")

print("Mascot Universe overlay installed: six profiles, routing core, schema, SwiftUI hub.")
