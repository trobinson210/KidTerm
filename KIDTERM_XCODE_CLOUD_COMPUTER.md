# KidTerm Universal Xcode Cloud Computer

## Purpose

This workflow gives KidTerm an on-demand remote macOS/Xcode build worker controlled from an iPhone. The iPhone remains the development controller; GitHub-hosted macOS runs Apple's Xcode toolchain. It does not install Xcode on iOS and does not require the user to own a Mac.

## Start a build

1. Open the KidTerm repository in Safari or the GitHub app.
2. Open **Actions** and select **KidTerm Xcode Cloud Computer**.
3. Tap **Run workflow** and choose `simulator`, `archive`, or `both`.
4. Open the run to inspect build logs.
5. Download the `KidTerm-Xcode-Computer-*` artifact when it completes.

A push to `main` that changes `KidTerm-upload.zip` or this workflow also starts both build paths.

## Signing and installation

This first phase produces unsigned device outputs. An unsigned IPA is not installable on an iPhone. A later signing/release phase needs a valid Apple certificate, matching provisioning profile, correct entitlements, and the appropriate registered device or distribution channel. Store signing material only in protected GitHub Actions secrets/environments; never commit certificates, private keys, or provisioning profiles.

## Cost and limits

GitHub-hosted macOS runner usage is subject to plan-specific included minutes and billing. Public and private repositories do not necessarily have the same free allowance. Check the repository owner's Actions billing page before relying on repeated builds.

## Architecture

- **KidTerm on iPhone:** source editing, workflow controls, build status and artifact browsing. Native in-app controls are a separate app-source integration task.
- **GitHub Actions macOS runner:** Xcode, XcodeGen, simulator compilation and generic iOS archive.
- **TriGear:** future orchestration layer for authorized build jobs and status reporting.
- **Termux:** optional Android/Linux execution node; it does not replace Xcode or the macOS runner.

## Implementation boundary

This phase adds the remote Xcode runner and operating guide while preserving the existing `kidterm-build.yml`. It does not yet add a SwiftUI screen or automatic IPA signing. Those require editing the native app source contained in the source package and configuring the owner's Apple signing credentials.
