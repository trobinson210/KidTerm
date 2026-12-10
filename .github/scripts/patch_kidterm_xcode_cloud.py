#!/usr/bin/env python3
"""Apply the KidTerm Xcode Cloud Computer integration to the packaged Swift source.

The repository currently stores the app source in KidTerm-upload.zip. Keeping this
small, idempotent overlay in version control avoids silently editing the uploaded
binary ZIP and ensures the cloud-built app uses the same workflow that builds it.
"""
from pathlib import Path

source = Path("_kidterm_source/CloudBuild.swift")
if not source.is_file():
    raise SystemExit(f"Missing packaged source file: {source}")

text = source.read_text(encoding="utf-8")
changes = 0

def replace_once(old: str, new: str, label: str) -> None:
    global text, changes
    if new in text:
        return
    if old not in text:
        raise SystemExit(f"Could not safely apply {label}: expected source text not found")
    text = text.replace(old, new, 1)
    changes += 1

replace_once(
    "static func start(_ token: String, _ repo: String) async throws {",
    'static func start(_ token: String, _ repo: String, buildMode: String = "both") async throws {',
    "workflow dispatch signature",
)
replace_once(
    '"/repos/\\(repo)/actions/workflows/build.yml/dispatches", ["ref": branch]',
    '"/repos/\\(repo)/actions/workflows/kidterm-xcode-cloud.yml/dispatches", ["ref": branch, "inputs": ["build_mode": buildMode]]',
    "Xcode workflow dispatch endpoint",
)
replace_once(
    'The repo has no build.yml workflow on “\\(branch)” that can be started by hand. Push .github/workflows/build.yml (with workflow_dispatch) first.',
    'The repo has no kidterm-xcode-cloud.yml workflow on “\\(branch)” that can be started by hand. Merge the Xcode Cloud Computer workflow to the default branch first.',
    "workflow dispatch error guidance",
)
replace_once(
    '"/repos/\\(repo)/actions/runs?per_page=1"',
    '"/repos/\\(repo)/actions/workflows/kidterm-xcode-cloud.yml/runs?per_page=1"',
    "workflow-specific run query",
)
replace_once(
    "    @State private var runs: [String: CloudRun] = [:]",
    '    @State private var runs: [String: CloudRun] = [:]\n    @State private var buildMode = "both"',
    "build mode state",
)
replace_once(
    "            } else {\n                ForEach(linked, id: \\.path) { p in",
    '''            } else {
                Picker("Xcode build", selection: $buildMode) {
                    Text("Both").tag("both")
                    Text("Simulator").tag("simulator")
                    Text("iPhone archive").tag("archive")
                }
                .pickerStyle(.segmented)
                ForEach(linked, id: \\.path) { p in''',
    "build mode picker",
)
replace_once(
    "            try await CloudBuild.start(token, repo)",
    "            try await CloudBuild.start(token, repo, buildMode: buildMode)",
    "build mode dispatch",
)

source.write_text(text, encoding="utf-8")
print(f"Applied {changes} Xcode Cloud source integration changes.")
