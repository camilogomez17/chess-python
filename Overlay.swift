import AppKit

// The center stays clear so the recognizer can read the piece underneath.
final class Marker: NSView {
    var destination = false
    var promotion = ""

    override func draw(_ dirtyRect: NSRect) {
        let thickness = max(1, min(5, bounds.width * 0.06))
        let path = NSBezierPath(rect: bounds.insetBy(dx: thickness / 2, dy: thickness / 2))
        path.lineWidth = thickness
        if destination {
            let dash: [CGFloat] = [thickness * 3, thickness]
            path.setLineDash(dash, count: dash.count, phase: 0)
        }
        NSColor(srgbRed: 0.05, green: 1, blue: 0.25, alpha: 1).setStroke()
        path.stroke()
        if !promotion.isEmpty {
            let font = NSFont.boldSystemFont(ofSize: max(9, bounds.width * 0.17))
            (promotion as NSString).draw(at: .zero, withAttributes: [
                .font: font, .foregroundColor: NSColor.black, .backgroundColor: NSColor.green
            ])
        }
    }
}

func panel(destination: Bool) -> NSPanel {
    let window = NSPanel(contentRect: .zero, styleMask: [.borderless, .nonactivatingPanel],
                         backing: .buffered, defer: false)
    window.isOpaque = false
    window.backgroundColor = .clear
    window.hasShadow = false
    window.ignoresMouseEvents = true
    window.hidesOnDeactivate = false
    window.level = .floating
    window.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .ignoresCycle]
    window.animationBehavior = .none
    let marker = Marker()
    marker.destination = destination
    window.contentView = marker
    return window
}

let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let windows = [panel(destination: false), panel(destination: true)]

func render(_ line: String) {
    let fields = line.split(separator: " ")
    let numbers = fields.prefix(8).compactMap { Double($0) }
    guard numbers.count == 8, let primary = NSScreen.screens.first else {
        windows.forEach { $0.orderOut(nil) }
        return
    }
    for (i, window) in windows.enumerated() {
        let j = i * 4
        let rect = NSRect(x: numbers[j], y: primary.frame.maxY - numbers[j+1] - numbers[j+3],
                          width: numbers[j+2], height: numbers[j+3])
        window.setFrame(rect, display: false)
        let marker = window.contentView as? Marker
        marker?.promotion = i == 1 && fields.count == 9 ? String(fields[8]) : ""
        marker?.needsDisplay = true
        window.orderFrontRegardless()
    }
}

DispatchQueue.global().async {
    while let line = readLine() {
        DispatchQueue.main.async { render(line) }
    }
    DispatchQueue.main.async { app.terminate(nil) }
}
app.run()
