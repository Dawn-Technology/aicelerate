# An unstaged change for review-local: a debug print and a force unwrap.
cat > Sources/Greeter.swift <<'SWIFT'
import os

struct Greeter {
    private let logger = Logger(subsystem: "app", category: "greeter")

    func greet(_ name: String?) -> String {
        print("greeting \(name!)")
        return "Hello, \(name!)!"
    }
}
SWIFT
