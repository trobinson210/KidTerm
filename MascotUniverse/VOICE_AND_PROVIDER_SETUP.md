# AI, Voice, Memory, and Integration Setup

## AI providers

- Local: run an Ollama-compatible server reachable from the KidTerm runtime, default `http://127.0.0.1:11434`, and select an installed model.
- Remote: configure an OpenAI-compatible endpoint and model. Put the API key in the platform secret store and expose it to the service as `KIDTERM_AI_API_KEY`; never commit keys or place them in mascot memory.
- Local-first mode does not send data remotely unless the user explicitly enables remote fallback.
- The Python provider module is a service-layer reference implementation. The iOS app still needs a host-side provider adapter and secure credential UI before remote AI is usable in the native UI.

## Voice

The native iOS voice service uses Apple's Speech and AVFoundation frameworks. The app must request microphone and speech-recognition permission at runtime and explain why before prompting. Speech is not recorded or retained by default. Text-to-speech uses the selected mascot's voice settings where available.

## Memory

Memory is off until the user opts in. Only preferences, project summaries, and learning progress are accepted. Credentials, access tokens, payment data, and other secrets must never be stored. Memory has a configurable expiry (default 90 days), can be listed/exported/deleted, and disabling consent clears stored entries.

## Integrations

The integration registry defines explicit capability names. The host app must register real callbacks for its own terminal, build, MathMind, TriGear, and GitHub APIs. Unknown or unregistered integrations return `not_connected`. Terminal execution and repository writes require a short-lived, single-use approval token. The registry does not invoke a shell, network, or external service by itself.

## Current status

Provider protocols, local-first/fallback policy, SQLite memory, capability approvals, integration registry, and unit tests are implemented in the Python service layer. Production app wiring, model installation, iOS voice permission UX, Keychain-backed remote credentials, and real host adapters remain dependent on KidTerm runtime APIs and user configuration.
