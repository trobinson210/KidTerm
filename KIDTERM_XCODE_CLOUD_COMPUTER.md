# KidTerm Universal Xcode Cloud Computer

## Purpose

This feature makes a GitHub-hosted macOS machine with Apple's Xcode toolchain available from KidTerm on iPhone. The iPhone remains the control device; the actual Xcode build runs on macOS in GitHub Actions. It does not install macOS or Xcode on iOS and does not require the user to own a Mac.

## Use it from KidTerm

The packaged KidTerm app already has a **Cloud Mac build** section in Control Center. This feature overlays a small update onto the packaged `CloudBuild.swift` at build time so that section controls this dedicated Xcode workflow.

1. Enable GitHub in KidTerm's TriGear extensions.
2. Add a GitHub token with the required repository and Actions permissions.
3. Link the project folder to `trobinson210/KidTerm` (or another repository containing the same workflow and source package).
4. Open **Control** and find **Cloud Mac build**.
5. Choose **Both**, **Simulator**, or **iPhone archive**.
6. Tap **Start build**. Use **Check** to inspect status and **Get app** to retrieve the completed workflow artifact.

The app queries only runs for `kidterm-xcode-cloud.yml`, not unrelated Actions runs. The build-mode picker is shown in the existing Control Center section.

## Start from GitHub

1. Open the repository in Safari or the GitHub app.
2. Open **Actions** and select **KidTerm Xcode Cloud Computer**.
3. Tap **Run workflow** and choose `simulator`, `archive`, or `both`.
4. Inspect the run logs and download its `KidTerm-Xcode-Computer-*` artifact.

A push to `main` or `feature/**` that changes `KidTerm-upload.zip` or this workflow starts both build paths.

## Source integration overlay

The repository's app source is stored in the binary `KidTerm-upload.zip`. The script `.github/scripts/patch_kidterm_xcode_cloud.py` safely and idempotently patches the extracted `CloudBuild.swift` before compilation:
- dispatches to `kidterm-xcode-cloud.yml`;
- sends the selected build mode;
- queries runs for that workflow only;
- adds a build-mode picker to the existing Control Center UI.

The original ZIP is not rewritten by this overlay. Future changes to the packaged source should preserve these integration points or update the overlay accordingly.

## Signing and installation

The current workflow creates an unsigned generic iOS archive and an unsigned IPA. These are useful build outputs but an unsigned IPA is **not installable directly** on an iPhone. Installing or distributing a signed app requires a valid Apple certificate, matching provisioning profile, correct entitlements, and an authorized distribution method. Signing credentials must be stored only in protected GitHub Actions secrets/environments, never committed to the repository.

## Cost and limits

GitHub-hosted macOS runner usage is subject to the repository owner's plan-specific included minutes and billing. Public and private repositories do not necessarily have the same free allowance. Check the owner's Actions billing page before relying on repeated builds.

## Architecture and boundaries

- **KidTerm on iPhone:** native project management, build-mode selection, dispatch, run status, logs/diagnostics, and artifact retrieval.
- **GitHub Actions macOS runner:** Xcode, XcodeGen, iOS Simulator compilation, generic iOS archive and artifact packaging.
- **TriGear:** can later coordinate authorized build jobs and route them to suitable platform nodes.
- **Termux:** optional Android/Linux execution node; it cannot replace Xcode or the macOS runner.

This is a remote Xcode build control system, not the macOS Xcode desktop UI streamed to the phone. Simulator compilation is possible on the runner; an iOS Simulator app bundle is not a physical-iPhone install package.
