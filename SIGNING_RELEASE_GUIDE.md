# KidTerm Native Sign & Release Manager

KidTerm's on-device Release Manager inspects IPA packages, reads bundle/version/profile metadata, checks for common packaging problems, keeps a limited release history, and can share a signing checklist. iOS does not permit an ordinary iPhone app to run Apple's `codesign` tool or to silently install arbitrary applications. The Mac-hosted GitHub Actions workflow performs the actual Xcode signing and packaging.

## GitHub Actions signing secrets

In **Settings → Secrets and variables → Actions**, create these repository secrets:

- `IOS_CERTIFICATE_P12_BASE64`: base64-encoded Apple signing certificate exported as a `.p12` file.
- `IOS_CERTIFICATE_PASSWORD`: password used when exporting that `.p12`.
- `IOS_PROVISIONING_PROFILE_BASE64`: base64-encoded provisioning profile for `com.tridall.kidterm`.
- `IOS_KEYCHAIN_PASSWORD`: a new temporary keychain password used by the workflow runner.

Create the base64 values on a trusted Mac. Do not commit certificates, private keys, passwords, or provisioning profiles to the repository. Do not paste them into KidTerm, source files, issue comments, or chat.

Example commands on macOS:

```sh
base64 -i signing-certificate.p12 | tr -d '\n'
base64 -i KidTerm.mobileprovision | tr -d '\n'
```

## Which profile should I use?

- **Development profile:** use an Apple Development certificate and register the target iPhone UDID in the profile.
- **Ad Hoc profile:** use an Apple Distribution certificate and include every target iPhone UDID. This is the appropriate route for installing a test IPA on registered devices outside TestFlight.
- **App Store profile:** use an Apple Distribution certificate. This creates an App Store distribution package; it is not a direct SideStore/device-install profile.
- **Enterprise profile:** only for organizations eligible for Apple's enterprise distribution program.

The workflow checks the profile expiration, App ID authorization, development device list, imported signing identity, resulting code signature, team identifier, and embedded profile. It selects Apple Development for a development profile and Apple Distribution otherwise.

## Build and retrieve

1. Push a commit to `main` or open **Actions → KidTerm iOS Build → Run workflow**.
2. Wait for the macOS job to finish.
3. Download the `KidTerm-iOS-build` artifact.
4. Read `KidTerm-release-manifest.txt` before using an IPA.
5. Import the IPA into KidTerm's Control → Release check to inspect its bundle ID, signature marker, embedded profile, expiration, and offline Python/MathMind payload.

A green build with no Apple signing secrets produces an **unsigned IPA**. It is a compilation/package result, not an installable iPhone release. A signed IPA still must match the chosen distribution channel and device authorization.

## Self-release safety

KidTerm can prepare and validate its own future build through this pipeline. Installing an update over the currently running iOS app is still controlled by iOS and the selected Apple-authorized distribution channel; an app cannot replace itself silently.
