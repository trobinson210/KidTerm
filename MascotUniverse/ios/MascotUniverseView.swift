import SwiftUI

private struct KidTermMascot: Identifiable {
    let id: String
    let name: String
    let title: String
    let symbol: String
    let color: Color
    let greeting: String
    let specialties: String
}

private enum KidTermMascotCatalog {
    static let all: [KidTermMascot] = [
        .init(id: "KT", name: "K-T", title: "KidTerm Robot", symbol: "cpu", color: .cyan,
              greeting: "Welcome back! What are we building today?",
              specialties: "KidTerm guidance · terminal help · build coordination"),
        .init(id: "MathWise", name: "MathWise", title: "Owl Professor", symbol: "function", color: .orange,
              greeting: "Let's make a difficult idea easier to understand.",
              specialties: "Mathematics · reasoning · MathMind"),
        .init(id: "GeoFox", name: "GeoFox", title: "Geometry Explorer", symbol: "cube.transparent", color: .blue,
              greeting: "Ready to explore a new dimension?",
              specialties: "Geometry · 3D shapes · spatial design"),
        .init(id: "PatternPanda", name: "PatternPanda", title: "Logic Analyzer", symbol: "square.grid.3x3", color: .purple,
              greeting: "Let's follow the clues and find the pattern.",
              specialties: "Logic · algorithms · debugging"),
        .init(id: "DragonMath", name: "DragonMath", title: "Problem Solver", symbol: "sparkles", color: .green,
              greeting: "Big challenge? Great! Let's tackle it together.",
              specialties: "Practice · problem solving · experiments"),
        .init(id: "SpaceCat", name: "SpaceCat", title: "The Inventor", symbol: "atom", color: .indigo,
              greeting: "What shall we discover or invent today?",
              specialties: "Science · invention · exploration")
    ]
}

// Replace this provider with the approved local/remote AI adapter. The default
// implementation intentionally makes no claim that an AI request was executed.
@MainActor
protocol KidTermMascotConversationProvider {
    func reply(to message: String, as mascot: KidTermMascot) async -> String
}

@MainActor
private struct MascotProviderNotConnected: KidTermMascotConversationProvider {
    func reply(to message: String, as mascot: KidTermMascot) async -> String {
        "The \(mascot.name) companion interface is ready. Connect an approved AI provider to enable live conversations. Your message has not been sent to an AI service."
    }
}

struct MascotUniverseView: View {
    @State private var selectedID = "KT"
    @State private var message = ""
    @State private var reply = ""
    @State private var isThinking = false

    private var selected: KidTermMascot {
        KidTermMascotCatalog.all.first(where: { $0.id == selectedID }) ?? KidTermMascotCatalog.all[0]
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                VStack(alignment: .leading, spacing: 5) {
                    Text("KidTerm Mascot Universe")
                        .font(.largeTitle.bold())
                    Text("Six friends. Infinite possibilities.")
                        .font(.subheadline)
                        .foregroundStyle(.secondary)
                }

                LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 12) {
                    ForEach(KidTermMascotCatalog.all) { mascot in
                        Button {
                            selectedID = mascot.id
                            reply = mascot.greeting
                        } label: {
                            VStack(alignment: .leading, spacing: 10) {
                                Image(systemName: mascot.symbol)
                                    .font(.system(size: 30, weight: .semibold))
                                    .foregroundStyle(mascot.color)
                                    .frame(maxWidth: .infinity, alignment: .leading)
                                Text(mascot.name).font(.headline)
                                Text(mascot.title).font(.caption).foregroundStyle(.secondary)
                            }
                            .padding(14)
                            .frame(maxWidth: .infinity, minHeight: 112, alignment: .leading)
                            .background(selectedID == mascot.id ? mascot.color.opacity(0.16) : Color(.secondarySystemBackground))
                            .clipShape(RoundedRectangle(cornerRadius: 16))
                            .overlay(RoundedRectangle(cornerRadius: 16).stroke(selectedID == mascot.id ? mascot.color : .clear, lineWidth: 2))
                        }
                        .buttonStyle(.plain)
                        .accessibilityLabel("\(mascot.name), \(mascot.title)")
                    }
                }

                VStack(alignment: .leading, spacing: 10) {
                    HStack {
                        Image(systemName: selected.symbol)
                            .foregroundStyle(selected.color)
                        Text("Meet \(selected.name)").font(.title2.bold())
                    }
                    Text(selected.greeting)
                    Text(selected.specialties)
                        .font(.caption)
                        .foregroundStyle(.secondary)
                    TextField("Ask \(selected.name)…", text: $message, axis: .vertical)
                        .textFieldStyle(.roundedBorder)
                        .lineLimit(2...4)
                    Button {
                        Task { await sendMessage() }
                    } label: {
                        Label(isThinking ? "Preparing…" : "Send", systemImage: "paperplane.fill")
                            .frame(maxWidth: .infinity)
                    }
                    .buttonStyle(.borderedProminent)
                    .disabled(message.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty || isThinking)
                    if !reply.isEmpty {
                        Text(reply)
                            .font(.callout)
                            .padding(12)
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .background(Color(.secondarySystemBackground))
                            .clipShape(RoundedRectangle(cornerRadius: 12))
                    }
                    Text("AI provider status: not connected")
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                }
                .padding(16)
                .background(Color(.tertiarySystemBackground))
                .clipShape(RoundedRectangle(cornerRadius: 18))
            }
            .padding()
        }
        .navigationTitle("Mascots")
    }

    @MainActor
    private func sendMessage() async {
        let text = message.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return }
        isThinking = true
        defer { isThinking = false }
        reply = await MascotProviderNotConnected().reply(to: text, as: selected)
    }
}
