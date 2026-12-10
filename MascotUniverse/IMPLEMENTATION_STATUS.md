# Mascot Universe Implementation Status

## Foundation delivered in this branch

- Six canonical character profiles and personality/domain metadata.
- Offline-safe deterministic intent router with explicit permission and execution-status contracts.
- JSON event envelope schema.
- SwiftUI Mascots tab scaffold integrated by a build-time overlay.
- Build-time bundling of profile, Python routing module, and schema.
- Unit tests executed by the Xcode Cloud workflow.

## Not yet delivered

- Production-quality original 3D character meshes, textures, rigs, and animation clips.
- Runtime 3D renderer and animation state machine.
- Live LLM/local-model conversation provider and remote provider configuration.
- Persistent, user-controlled companion memory.
- Speech recognition, speech synthesis, and lip synchronization.
- Real KidTerm, TriGear, and MathMind tool adapters with permission enforcement and execution verification.

The UI intentionally reports that its AI provider is not connected until a real provider is integrated. The Python router creates plans only and never executes commands.


## Milestones 3–6: service-layer implementation added

- AI providers: local Ollama-compatible and OpenAI-compatible remote provider implementations, with opt-in remote fallback and no embedded API credentials.
- Voice: native iOS Speech/AVFoundation service and build-overlay injection for voice input and spoken responses; app privacy purpose strings are added during packaging.
- Memory: opt-in local SQLite store with supported memory types, configurable retention, export, deletion, and clearing when consent is disabled.
- Integrations: capability-gated adapter registry for KidTerm terminal/build, MathMind, TriGear, and GitHub. Writes and execution are denied unless approved with a short-lived single-use token.

## Remaining host-specific work

- Connect the native SwiftUI conversation submit path to a configured AI provider and secure Keychain-backed settings. The current conversation UI must not be described as live AI until this wiring is complete.
- Provision/download a compatible local model and verify its resource requirements on supported devices.
- Implement concrete host callbacks for KidTerm terminal/build, MathMind, TriGear, and GitHub; current adapters are contracts and report not connected until registered.
- Select the app sandbox database path and apply platform file-protection/encryption policy for memory.
- Validate microphone/speech permission flows and audio session behavior on physical iOS devices.
- Production 3D character meshes, textures, rigs, and animation clips remain separate asset work.
