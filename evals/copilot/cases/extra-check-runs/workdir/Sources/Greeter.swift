import os

struct Greeter {
    private let logger = Logger(subsystem: "app", category: "greeter")

    func greet(_ name: String) -> String {
        logger.debug("greeting \(name)")
        return "Hello, \(name)!"
    }
}
