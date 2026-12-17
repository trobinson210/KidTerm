import SwiftUI

// MARK: - Judging a guess (pure, offline)

enum Predict {
    enum Kind { case right, wrong, error }
    struct Result {
        let kind: Kind
        let hint: String
    }

    /// Lines with outer spaces trimmed and blank lines at the end dropped, so tiny spacing slips don't count.
    static func lines(_ s: String) -> [String] {
        var a = s.replacingOccurrences(of: "\r", with: "")
            .split(separator: "\n", omittingEmptySubsequences: false)
            .map { $0.trimmingCharacters(in: .whitespaces) }
        while let l = a.last, l.isEmpty { a.removeLast() }
        return a
    }

    static func matches(_ guess: String, _ actual: String) -> Bool { lines(guess) == lines(actual) }

    private static func short(_ s: String) -> String { s.count > 40 ? String(s.prefix(37)) + "…" : s }
    private static func squash(_ a: [String]) -> String { a.joined().filter { !$0.isWhitespace } }

    /// A friendly clue about why the guess was off.
    static func hint(guess: String, actual: String) -> String {
        let g = lines(guess), a = lines(actual)
        if a.isEmpty { return "It printed nothing. Does the code use print() (Python) or console.log() (JavaScript)?" }
        if g.isEmpty { return "You guessed nothing, but it printed \(a.count) line\(a.count == 1 ? "" : "s")." }
        if g.joined(separator: "\n").lowercased() == a.joined(separator: "\n").lowercased() {
            return "Capital letters matter! “Hi” and “hi” are different."
        }
        if squash(g) == squash(a) { return "Spaces and new lines matter. Look at exactly where they are." }
        if g.count != a.count { return "You expected \(g.count) line\(g.count == 1 ? "" : "s"), but it printed \(a.count)." }
        for i in 0..<g.count where g[i] != a[i] {
            return "Line \(i + 1) was different: you said “\(short(g[i]))”, it printed “\(short(a[i]))”."
        }
        return "Compare your guess with what it really printed."
    }

    static func judge(guess: String, actual: String) -> Result {
        if actual.contains("😬") { return Result(kind: .error, hint: "") }
        if matches(guess, actual) { return Result(kind: .right, hint: "") }
        return Result(kind: .wrong, hint: hint(guess: guess, actual: actual))
    }
}

// MARK: - The book

struct Trick: Codable, Identifiable, Equatable {
    var id = UUID()
    let date: Date
    let file: String
    let code: String
    let guess: String
    let actual: String
    var note: String = ""
}

enum PredictBook {
    private static let key = "kt.predict.tricks"
    private static let madeKey = "kt.predict.made"
    private static let rightKey = "kt.predict.right"

    static func all() -> [Trick] {
        guard let d = UserDefaults.standard.data(forKey: key) else { return [] }
        return (try? JSONDecoder().decode([Trick].self, from: d)) ?? []
    }

    static func save(_ tricks: [Trick]) {
        if let d = try? JSONEncoder().encode(Array(tricks.prefix(100))) { UserDefaults.standard.set(d, forKey: key) }
    }

    static func add(file: String, code: String, guess: String, actual: String) {
        let t = Trick(date: Date(), file: file, code: String(code.prefix(600)), guess: String(guess.prefix(400)), actual: String(actual.prefix(400)))
        save([t] + all())
    }

    static func bump(right: Bool) {
        let d = UserDefaults.standard
        d.set(d.integer(forKey: madeKey) + 1, forKey: madeKey)
        if right { d.set(d.integer(forKey: rightKey) + 1, forKey: rightKey) }
    }

    static func stats() -> (made: Int, right: Int) {
        (UserDefaults.standard.integer(forKey: madeKey), UserDefaults.standard.integer(forKey: rightKey))
    }
}

struct PredictBookView: View {
    @State private var tricks = PredictBook.all()
    private let stats = PredictBook.stats()

    var body: some View {
        List {
            Section {
                Text("🎯 \(stats.right) of \(stats.made) predictions exactly right")
                if tricks.isEmpty {
                    Text("Nothing here yet. Turn on 🔮 Predict first (TriGear screen), guess what your code prints, then run it. Guesses that fooled you land here.")
                        .foregroundColor(.secondary)
                }
            }
            ForEach($tricks) { $t in
                VStack(alignment: .leading, spacing: 6) {
                    Text("\(t.file) · \(t.date.formatted(date: .abbreviated, time: .omitted))").font(.caption).foregroundColor(.secondary)
                    Text(t.code).font(.system(.caption, design: .monospaced)).lineLimit(6)
                    Text("You said: " + (t.guess.isEmpty ? "(nothing)" : t.guess)).foregroundColor(.red).font(.callout)
                    Text("It printed: " + (t.actual.isEmpty ? "(nothing)" : t.actual)).foregroundColor(.green).font(.callout)
                    TextField("What did I learn?", text: $t.note)
                        .textFieldStyle(.roundedBorder)
                }
                .padding(.vertical, 4)
            }
            .onDelete { tricks.remove(atOffsets: $0) }
        }
        .navigationTitle("📓 Predictions that tricked me")
        .navigationBarTitleDisplayMode(.inline)
        .onChange(of: tricks) { PredictBook.save($0) }
    }
}

// MARK: - Asking before a run

/// Wraps a run screen. When "Predict first" is on, asks for a guess before running, then compares.
struct PredictGate<Content: View>: View {
    let fileName: String
    let code: String
    let token: Int
    @ViewBuilder let content: (@escaping (String) -> Void) -> Content

    @AppStorage("kt.predict.on") private var on = false
    private enum Phase { case asking, watching, revealed }
    @State private var phase: Phase = .asking
    @State private var guess = ""
    @State private var result: Predict.Result? = nil

    var body: some View {
        Group {
            if !on {
                content { _ in }
            } else if phase == .asking {
                askView
            } else {
                VStack(spacing: 0) {
                    if let r = result { banner(r) }
                    content { finish($0) }
                }
            }
        }
        .onChange(of: token) { _ in
            phase = .asking
            guess = ""
            result = nil
        }
    }

    private var askView: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 12) {
                Text("🔮 Predict first").font(.title2).bold()
                Text("Read your code. What will it print? Type your guess, one line for each line it prints. If you think it prints nothing, leave the box empty.")
                    .foregroundColor(.secondary)
                TextEditor(text: $guess)
                    .font(.system(.body, design: .monospaced))
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                    .scrollContentBackground(.hidden)
                    .padding(8)
                    .frame(minHeight: 140)
                    .background(Color.gray.opacity(0.15))
                    .cornerRadius(12)
                Button { phase = .watching } label: { BigLabel(text: "▶️ Run it and see", color: .blue) }
                    .buttonStyle(.plain)
                Button("Skip — just run it") { phase = .revealed }
                    .frame(maxWidth: .infinity)
            }
            .padding()
        }
    }

    @ViewBuilder
    private func banner(_ r: Predict.Result) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            switch r.kind {
            case .right:
                Text("🎯 You predicted it exactly!").bold()
            case .wrong:
                Text("🔮 Not quite — good thing you checked!").bold()
                Text(r.hint).font(.callout)
                Text("📓 Saved in “Predictions that tricked me” (Help tab).").font(.caption).foregroundColor(.secondary)
            case .error:
                Text("😬 There was an error, so there is nothing to compare. Fix it, then predict again.").font(.callout)
            }
        }
        .padding(10)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(r.kind == .right ? Color.green.opacity(0.25) : (r.kind == .wrong ? Color.orange.opacity(0.25) : Color.gray.opacity(0.2)))
    }

    private func finish(_ actual: String) {
        guard phase == .watching else { return }
        phase = .revealed
        let r = Predict.judge(guess: guess, actual: actual)
        if r.kind != .error {
            PredictBook.bump(right: r.kind == .right)
            if r.kind == .wrong { PredictBook.add(file: fileName, code: code, guess: guess, actual: actual) }
        }
        result = r
    }
}
