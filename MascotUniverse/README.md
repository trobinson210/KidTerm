# KidTerm Mascot Universe

The official KidTerm mascot universe contains six 3D character identities and a shared companion architecture.

## Characters

- K-T — primary KidTerm guide and coordinator.
- MathWise — mathematics and learning.
- GeoFox — geometry and spatial exploration.
- PatternPanda — logic, patterns, and algorithms.
- DragonMath — problem-solving and practice challenges.
- SpaceCat — science, invention, and exploration.

## Current implementation boundary

This repository addition establishes versioned character profiles, a deterministic routing core, tests, an iOS companion-hub UI scaffold, and a build-time source overlay. It does **not** claim that production 3D models, animation rigs, voice synthesis, speech recognition, or an LLM-backed AI service are complete.

The app UI is designed around a provider protocol so a local model, approved remote model, or future KidTerm/MathMind adapter can be connected without coupling the interface to one vendor.

## Design direction

Original, family-friendly 3D animated-film-inspired characters. Do not use copyrighted studio logos, character likenesses, or proprietary assets. Production character models and animation clips are separate asset deliverables.

## Layout

- `profiles/characters.json`: canonical character registry.
- `core/mascot_engine.py`: offline-safe intent routing and action-plan contracts.
- `tests/test_mascot_engine.py`: standard-library unit tests.
- `ios/MascotUniverseView.swift`: native SwiftUI hub scaffold.
- `schemas/mascot-event.schema.json`: event envelope schema.
- `.github/scripts/install_mascot_universe.py`: build-time overlay installer.
