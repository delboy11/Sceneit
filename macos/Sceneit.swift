import Cocoa

final class AppDelegate: NSObject, NSApplicationDelegate {
    private let server = Process()
    private var timer: Timer?
    private var editorURL: URL?
    private var attempts = 0
    private let status = NSTextField(labelWithString: "편집 화면을 여는 중입니다…")
    private var window: NSWindow!
    private var readyFile: URL!
    private var logFile: URL!
    private var quitting = false

    func applicationDidFinishLaunching(_ notification: Notification) {
        let menu = NSMenu()
        let item = NSMenuItem()
        let appMenu = NSMenu()
        appMenu.addItem(withTitle: "Sceneit 종료", action: #selector(quit), keyEquivalent: "q")
        item.submenu = appMenu
        menu.addItem(item)
        NSApp.mainMenu = menu

        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 430, height: 190),
                          styleMask: [.titled, .closable, .miniaturizable], backing: .buffered, defer: false)
        window.title = "Sceneit"
        window.isReleasedWhenClosed = false
        status.frame = NSRect(x: 24, y: 80, width: 385, height: 90)
        status.maximumNumberOfLines = 4
        window.contentView?.addSubview(status)
        let openButton = NSButton(title: "편집 화면 열기", target: self, action: #selector(openEditor))
        openButton.frame = NSRect(x: 20, y: 25, width: 160, height: 32)
        openButton.bezelStyle = .rounded
        window.contentView?.addSubview(openButton)
        let quitButton = NSButton(title: "종료", target: self, action: #selector(quit))
        quitButton.frame = NSRect(x: 310, y: 25, width: 95, height: 32)
        quitButton.bezelStyle = .rounded
        window.contentView?.addSubview(quitButton)
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)

        do {
            let work = ProcessInfo.processInfo.environment["SCENEIT_WORK"].map { URL(fileURLWithPath: $0, isDirectory: true) }
            let base = work?.deletingLastPathComponent() ?? FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
                .appendingPathComponent("Sceneit", isDirectory: true)
            try FileManager.default.createDirectory(at: base, withIntermediateDirectories: true,
                                                    attributes: [.posixPermissions: 0o700])
            readyFile = base.appendingPathComponent("ready-\(UUID().uuidString).txt")
            logFile = base.appendingPathComponent("app.log")
            FileManager.default.createFile(atPath: logFile.path, contents: nil,
                                           attributes: [.posixPermissions: 0o600])
            let log = try FileHandle(forWritingTo: logFile)
            server.executableURL = Bundle.main.resourceURL!.appendingPathComponent("server/sceneit-server")
            server.arguments = ["--ready-file", readyFile.path]
            var env = ProcessInfo.processInfo.environment
            env["SCENEIT_WORK"] = (work ?? base.appendingPathComponent("work", isDirectory: true)).path
            env["PATH"] = [base.appendingPathComponent("bin").path,
                           NSHomeDirectory() + "/.local/bin", "/opt/homebrew/bin", "/usr/local/bin",
                           "/usr/bin", "/bin", "/usr/sbin", "/sbin"].joined(separator: ":")
            env["PYTHONNOUSERSITE"] = "1"
            env["PYTHONUNBUFFERED"] = "1"
            server.environment = env
            server.currentDirectoryURL = base
            server.standardOutput = log
            server.standardError = log
            server.terminationHandler = { [weak self] _ in
                DispatchQueue.main.async {
                    guard let self = self, !self.quitting else { return }
                    self.fail("편집 서버가 종료됐습니다.")
                }
            }
            try server.run()
            timer = Timer.scheduledTimer(withTimeInterval: 0.15, repeats: true) { [weak self] _ in
                self?.checkReady()
            }
        } catch {
            fail("편집 서버를 시작하지 못했습니다. \(error.localizedDescription)")
        }
    }

    private func checkReady() {
        attempts += 1
        if let value = try? String(contentsOf: readyFile, encoding: .utf8),
           let url = URL(string: value), url.host == "127.0.0.1" {
            timer?.invalidate()
            editorURL = url
            status.stringValue = "브라우저에서 편집할 수 있습니다.\n작업을 마치면 Sceneit을 종료하세요.\n재실행 후 예전 탭에서 연결 오류가 뜨면 ‘편집 화면 열기’를 누르세요."
            openEditor()
        } else if attempts > 400 {
            timer?.invalidate()
            fail("편집 화면을 여는 데 시간이 너무 오래 걸립니다.")
        }
    }

    private func fail(_ message: String) {
        timer?.invalidate()
        status.stringValue = message
        let alert = NSAlert()
        alert.messageText = message
        alert.informativeText = "다시 실행해 주세요. 문제가 반복되면 app.log를 확인하세요."
        alert.addButton(withTitle: "확인")
        if logFile != nil { alert.addButton(withTitle: "로그 위치 보기") }
        if alert.runModal() == .alertSecondButtonReturn {
            NSWorkspace.shared.activateFileViewerSelecting([logFile])
        }
    }

    @objc private func openEditor() {
        if let url = editorURL { NSWorkspace.shared.open(url) }
    }

    @objc private func quit() { NSApp.terminate(nil) }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    func applicationWillTerminate(_ notification: Notification) {
        quitting = true
        timer?.invalidate()
        if server.isRunning { server.terminate() }
        if readyFile != nil { try? FileManager.default.removeItem(at: readyFile) }
    }

    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        window.makeKeyAndOrderFront(nil)
        openEditor()
        return true
    }
}

let application = NSApplication.shared
let delegate = AppDelegate()
application.delegate = delegate
application.setActivationPolicy(.regular)
application.run()
