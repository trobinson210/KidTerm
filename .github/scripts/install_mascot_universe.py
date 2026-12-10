#!/usr/bin/env python3
"""Install Mascot Universe and companion services into extracted KidTerm sources."""
from pathlib import Path
import shutil

source = Path("MascotUniverse")
root = Path("_kidterm_source")
view_source = source / "ios" / "MascotUniverseView.swift"
if not view_source.is_file() or not (root / "Views.swift").is_file():
    raise SystemExit("Required Mascot Universe or KidTerm app source is missing.")

view = root / "MascotUniverseView.swift"
shutil.copy2(view_source, view)
shutil.copy2(source / "ios" / "KidTermMascotVoice.swift", root / "KidTermMascotVoice.swift")

view_text = view.read_text(encoding="utf-8")
if "KidTermMascotVoice()" not in view_text:
    view_text = view_text.replace(
        "    @State private var isThinking = false",
        "    @State private var isThinking = false\n    @StateObject private var voice = KidTermMascotVoice()",
        1,
    )
    field = '                    TextField("Ask \\(selected.name)…", text: $message, axis: .vertical)\n                        .textFieldStyle(.roundedBorder)\n                        .lineLimit(2...4)'
    controls = field + """
                    HStack {
                        Button {
                            if voice.isListening { voice.stopListening() }
                            else { Task { await voice.startListening() } }
                        } label: {
                            Label(voice.isListening ? "Stop listening" : "Speak",
                                  systemImage: voice.isListening ? "stop.circle.fill" : "mic.fill")
                        }.buttonStyle(.bordered)
                        Button { voice.speak(reply) } label: {
                            Label("Read aloud", systemImage: "speaker.wave.2.fill")
                        }.buttonStyle(.bordered).disabled(reply.isEmpty)
                    }
                    if !voice.authorizationMessage.isEmpty {
                        Text(voice.authorizationMessage).font(.caption2).foregroundStyle(.secondary)
                    }"""
    if field not in view_text:
        raise SystemExit("Mascot text field anchor not found; refusing to inject voice UI.")
    view_text = view_text.replace(field, controls, 1)
    view_text = view_text.replace(
        '        .navigationTitle("Mascots")',
        '        .navigationTitle("Mascots")\n        .onChange(of: voice.transcript) { newValue in if !newValue.isEmpty { message = newValue } }\n        .onDisappear { voice.stopListening(); voice.stopSpeaking() }',
        1,
    )
    view.write_text(view_text, encoding="utf-8")

resource_root = root / "Resources" / "MascotUniverse"
resource_root.mkdir(parents=True, exist_ok=True)
for filename in ("characters.json",):
    shutil.copy2(source / "profiles" / filename, resource_root / filename)
for filename in ("mascot_engine.py", "ai_providers.py", "memory_store.py", "permissions.py", "integrations.py"):
    shutil.copy2(source / "core" / filename, resource_root / filename)
shutil.copy2(source / "schemas" / "mascot-event.schema.json", resource_root / "mascot-event.schema.json")

views = root / "Views.swift"
text = views.read_text(encoding="utf-8")
tab = '''            NavigationStack { MascotUniverseView() }
                .tabItem { Label("Mascots", systemImage: "sparkles") }
'''
if "MascotUniverseView()" not in text:
    if "TabView {" not in text:
        raise SystemExit("No root TabView found in Views.swift.")
    text = text.replace("TabView {", "TabView {\n" + tab, 1)
    views.write_text(text, encoding="utf-8")

print("Installed Mascot Universe profiles, AI/memory/permission/integration services, and voice UI.")
