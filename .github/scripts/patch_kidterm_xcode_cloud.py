#!/usr/bin/env python3
"""Integrate KidTerm's iPhone UI with the hosted Xcode workflow.

The repo stores the app source in KidTerm-upload.zip. This script patches the
extracted source during the macOS build, preserving the uploaded binary archive.
It supports both the newer CloudBuild.swift package and the older source archive.
"""
from pathlib import Path

root = Path("_kidterm_source")
cloud = root / "CloudBuild.swift"

def replace_once(text: str, old: str, new: str, label: str) -> str:
    if new in text:
        return text
    if old not in text:
        raise SystemExit(f"Could not safely apply {label}: expected source text not found")
    return text.replace(old, new, 1)

if cloud.is_file():
    text = cloud.read_text(encoding="utf-8")
    text = replace_once(text,
        "static func start(_ token: String, _ repo: String) async throws {",
        'static func start(_ token: String, _ repo: String, buildMode: String = "both") async throws {',
        "workflow dispatch signature")
    text = replace_once(text,
        '"/repos/\\(repo)/actions/workflows/build.yml/dispatches", ["ref": branch]',
        '"/repos/\\(repo)/actions/workflows/kidterm-xcode-cloud.yml/dispatches", ["ref": branch, "inputs": ["build_mode": buildMode]]',
        "Xcode workflow dispatch endpoint")
    text = replace_once(text,
        '"/repos/\\(repo)/actions/runs?per_page=1"',
        '"/repos/\\(repo)/actions/workflows/kidterm-xcode-cloud.yml/runs?per_page=1"',
        "workflow-specific run query")
    text = replace_once(text,
        "    @State private var runs: [String: CloudRun] = [:]",
        '    @State private var runs: [String: CloudRun] = [:]\n    @State private var buildMode = "both"',
        "build mode state")
    text = replace_once(text,
        "            } else {\n                ForEach(linked, id: \\.path) { p in",
        '''            } else {
                Picker("Xcode build", selection: $buildMode) {
                    Text("Both").tag("both")
                    Text("Simulator").tag("simulator")
                    Text("iPhone archive").tag("archive")
                }
                .pickerStyle(.segmented)
                ForEach(linked, id: \\.path) { p in''',
        "build mode picker")
    text = replace_once(text,
        "            try await CloudBuild.start(token, repo)",
        "            try await CloudBuild.start(token, repo, buildMode: buildMode)",
        "build mode dispatch")
    cloud.write_text(text, encoding="utf-8")
    print("Integrated the existing CloudBuild Control Center.")
else:
    # The current repository ZIP is an older source snapshot without CloudBuild.swift.
    # Add a dedicated Xcode tab instead of attempting to patch a nonexistent view.
    view = r'''import SwiftUI
import Foundation
import UIKit

private struct XcodeCloudRun: Identifiable {
    let id: Int
    let status: String
    let conclusion: String
    let branch: String
    let created: String
    let htmlURL: URL?

    var summary: String {
        if status == "completed" {
            return conclusion == "success" ? "Build succeeded" : "Build " + conclusion
        }
        return status == "in_progress" ? "Building on macOS…" : "Waiting for macOS runner…"
    }
}

private enum XcodeCloudComputerError: LocalizedError {
    case message(String)
    var errorDescription: String? {
        if case .message(let value) = self { return value }
        return "Unknown Xcode Cloud error."
    }
}

struct XcodeCloudComputerView: View {
    @AppStorage("kt.xcode.repo") private var repository = "trobinson210/KidTerm"
    @State private var buildMode = "both"
    @State private var statusMessage = "Connect GitHub to start a remote Xcode build."
    @State private var busy = false
    @State private var runs: [XcodeCloudRun] = []
    @State private var shareURL: URL?
    @State private var showShare = false

    var body: some View {
        Form {
            Section("Remote Xcode computer") {
                Text("KidTerm runs on your iPhone. GitHub supplies a hosted Mac running Apple's Xcode toolchain.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
                TextField("owner/repository", text: $repository)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                Picker("Build target", selection: $buildMode) {
                    Text("Both").tag("both")
                    Text("Simulator").tag("simulator")
                    Text("iPhone archive").tag("archive")
                }
                .pickerStyle(.segmented)
                Button {
                    Task { await startBuild() }
                } label: {
                    Label("Build with Xcode", systemImage: "hammer.fill")
                }
                .disabled(busy || TokenVault.load().isEmpty)
                if TokenVault.load().isEmpty {
                    Text("Add your GitHub token in KidTerm's GitHub settings first.")
                        .font(.caption)
                        .foregroundStyle(.orange)
                }
                Button {
                    Task { await refreshRuns() }
                } label: {
                    Label("Refresh build status", systemImage: "arrow.clockwise")
                }
                .disabled(busy || TokenVault.load().isEmpty)
            }

            Section("Build history") {
                if runs.isEmpty {
                    Text("No Xcode Cloud runs loaded yet.")
                        .foregroundStyle(.secondary)
                }
                ForEach(runs) { run in
                    VStack(alignment: .leading, spacing: 5) {
                        Text(run.summary).font(.headline)
                        Text("Branch: \(run.branch) · Run #\(run.id)")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                        Text(run.created)
                            .font(.caption2)
                            .foregroundStyle(.secondary)
                        if let url = run.htmlURL {
                            Link("Open build logs", destination: url)
                        }
                    }
                }
                if let latest = runs.first,
                   latest.status == "completed",
                   latest.conclusion == "success" {
                    Button {
                        Task { await downloadArtifact(for: latest) }
                    } label: {
                        Label("Download latest build artifact", systemImage: "arrow.down.circle")
                    }
                    .disabled(busy)
                }
            }

            Section("Status") {
                Text(statusMessage)
                    .font(.footnote)
                    .textSelection(.enabled)
            }

            Section("What runs where") {
                Label("Swift editing and build controls: iPhone", systemImage: "iphone")
                Label("Xcode compilation and archiving: GitHub macOS", systemImage: "desktopcomputer")
                Label("Signing and installation: requires valid Apple signing", systemImage: "checkmark.shield")
            }
        }
        .navigationTitle("Xcode Computer")
        .task { await refreshRuns() }
        .sheet(isPresented: $showShare) {
            if let url = shareURL {
                XcodeCloudActivityView(items: [url])
            }
        }
    }

    @MainActor
    private func startBuild() async {
        guard !busy else { return }
        guard validRepository else {
            statusMessage = "Enter a repository as owner/name."
            return
        }
        let token = TokenVault.load()
        guard !token.isEmpty else {
            statusMessage = "No GitHub token is saved in KidTerm."
            return
        }
        busy = true
        statusMessage = "Contacting GitHub and requesting a macOS Xcode runner…"
        defer { busy = false }
        do {
            let info = try await request(token, "GET", "/repos/\(repository)")
            let branch = ((info as? [String: Any])?["default_branch"] as? String) ?? "main"
            _ = try await request(token, "POST",
                "/repos/\(repository)/actions/workflows/kidterm-xcode-cloud.yml/dispatches",
                ["ref": branch, "inputs": ["build_mode": buildMode]])
            statusMessage = "GitHub accepted the request. Refresh build status in a moment."
            try? await Task.sleep(nanoseconds: 1_000_000_000)
            await refreshRuns()
        } catch {
            statusMessage = "Could not start build: " + error.localizedDescription
        }
    }

    @MainActor
    private func refreshRuns() async {
        guard !busy else { return }
        guard validRepository else {
            statusMessage = "Enter a repository as owner/name."
            return
        }
        let token = TokenVault.load()
        guard !token.isEmpty else { return }
        busy = true
        defer { busy = false }
        do {
            let value = try await request(token, "GET",
                "/repos/\(repository)/actions/workflows/kidterm-xcode-cloud.yml/runs?per_page=8")
            let objects = (value as? [String: Any])?["workflow_runs"] as? [[String: Any]] ?? []
            runs = objects.compactMap { item in
                guard let id = item["id"] as? Int else { return nil }
                return XcodeCloudRun(
                    id: id,
                    status: item["status"] as? String ?? "unknown",
                    conclusion: item["conclusion"] as? String ?? "",
                    branch: item["head_branch"] as? String ?? "",
                    created: item["created_at"] as? String ?? "",
                    htmlURL: (item["html_url"] as? String).flatMap(URL.init(string:))
                )
            }
            statusMessage = runs.isEmpty ? "No runs found for this workflow." : "Loaded \(runs.count) Xcode workflow run(s)."
        } catch {
            statusMessage = "Could not refresh runs: " + error.localizedDescription
        }
    }

    @MainActor
    private func downloadArtifact(for run: XcodeCloudRun) async {
        guard !busy else { return }
        let token = TokenVault.load()
        guard !token.isEmpty else { return }
        busy = true
        statusMessage = "Downloading the build artifact…"
        defer { busy = false }
        do {
            let value = try await request(token, "GET",
                "/repos/\(repository)/actions/runs/\(run.id)/artifacts?per_page=1")
            guard let artifact = ((value as? [String: Any])?["artifacts"] as? [[String: Any]])?.first,
                  let artifactID = artifact["id"] as? Int else {
                throw XcodeCloudComputerError.message("The successful run has no downloadable artifact.")
            }
            guard let url = URL(string: "https://api.github.com/repos/\(repository)/actions/artifacts/\(artifactID)/zip") else {
                throw XcodeCloudComputerError.message("The artifact address is invalid.")
            }
            var request = URLRequest(url: url)
            request.timeoutInterval = 300
            request.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
            request.setValue("application/vnd.github+json", forHTTPHeaderField: "Accept")
            let (temporary, response) = try await URLSession.shared.download(for: request)
            guard (response as? HTTPURLResponse)?.statusCode == 200 else {
                throw XcodeCloudComputerError.message("GitHub did not return the artifact ZIP.")
            }
            let destination = FileManager.default.temporaryDirectory
                .appendingPathComponent("KidTerm-Xcode-Computer-\(run.id).zip")
            try? FileManager.default.removeItem(at: destination)
            try FileManager.default.moveItem(at: temporary, to: destination)
            shareURL = destination
            showShare = true
            statusMessage = "Artifact downloaded. Share or save the ZIP from the iOS share sheet."
        } catch {
            statusMessage = "Artifact download failed: " + error.localizedDescription
        }
    }

    private var validRepository: Bool {
        let parts = repository.split(separator: "/")
        return parts.count == 2 && parts.allSatisfy {
            !$0.isEmpty && $0.allSatisfy { $0.isLetter || $0.isNumber || $0 == "-" || $0 == "_" || $0 == "." }
        }
    }

    private func request(_ token: String, _ method: String, _ path: String,
                         _ body: [String: Any]? = nil) async throws -> Any? {
        guard let url = URL(string: "https://api.github.com" + path) else {
            throw XcodeCloudComputerError.message("The GitHub API address is invalid.")
        }
        var req = URLRequest(url: url)
        req.httpMethod = method
        req.timeoutInterval = 90
        req.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
        req.setValue("application/vnd.github+json", forHTTPHeaderField: "Accept")
        req.setValue("2022-11-28", forHTTPHeaderField: "X-GitHub-Api-Version")
        if let body {
            req.httpBody = try JSONSerialization.data(withJSONObject: body)
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        }
        let (data, response) = try await URLSession.shared.data(for: req)
        let code = (response as? HTTPURLResponse)?.statusCode ?? 0
        let json = try? JSONSerialization.jsonObject(with: data)
        guard (200..<300).contains(code) else {
            let message = (json as? [String: Any])?["message"] as? String ?? "HTTP \(code)"
            throw XcodeCloudComputerError.message(message)
        }
        return json
    }
}

private struct XcodeCloudActivityView: UIViewControllerRepresentable {
    let items: [Any]
    func makeUIViewController(context: Context) -> UIActivityViewController {
        UIActivityViewController(activityItems: items, applicationActivities: nil)
    }
    func updateUIViewController(_ controller: UIActivityViewController, context: Context) {}
}
'''
    target = root / "XcodeCloudComputer.swift"
    target.write_text(view, encoding="utf-8")
    views = root / "Views.swift"
    if not views.is_file():
        raise SystemExit("Neither CloudBuild.swift nor Views.swift exists in the packaged source.")
    body = views.read_text(encoding="utf-8")
    if "XcodeCloudComputerView()" not in body:
        anchor = "TabView {"
        if anchor not in body:
            raise SystemExit("Could not find the root TabView in Views.swift.")
        insertion = '''TabView {
            NavigationStack { XcodeCloudComputerView() }
                .tabItem { Label("Xcode", systemImage: "hammer.fill") }
'''
        body = body.replace(anchor, insertion, 1)
        views.write_text(body, encoding="utf-8")
    print("Added a native Xcode Computer tab to the legacy KidTerm source.")

print("Xcode Cloud Computer source integration is ready.")
