import Cocoa
import IOKit.pwr_mgt

let destekKlasoru: URL = {
    let d = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("Çırak")
    try? FileManager.default.createDirectory(at: d, withIntermediateDirectories: true)
    return d
}()

/// Yalnız bağlantı ve ses aygıtı olayları yazılır; konuşma metni yazılmaz.
func kayit(_ s: String) {
    let satir = Data((ISO8601DateFormatter().string(from: Date()) + " " + s + "\n").utf8)
    let f = destekKlasoru.appendingPathComponent("uygulama.log")
    if let h = try? FileHandle(forWritingTo: f) {
        if (try? h.seekToEnd()) ?? 0 > 1_000_000 { try? h.truncate(atOffset: 0) }
        try? h.write(contentsOf: satir); try? h.close()
    } else { try? satir.write(to: f) }
}

/// Dahili ekranın parlaklığı. Apple'ın açık bir yolu yok; bulunamazsa hiçbir şey yapmaz.
enum Ekran {
    private typealias Yaz = @convention(c) (UInt32, Float) -> Int32
    private typealias Oku = @convention(c) (UInt32, UnsafeMutablePointer<Float>) -> Int32
    private static let kutuphane = dlopen("/System/Library/PrivateFrameworks/DisplayServices.framework/DisplayServices", RTLD_NOW)
    private static func islev<T>(_ ad: String, _ tur: T.Type) -> T? {
        guard let kutuphane, let f = dlsym(kutuphane, ad) else { return nil }
        return unsafeBitCast(f, to: tur)
    }
    private static var dahili: UInt32? {
        var ids = [CGDirectDisplayID](repeating: 0, count: 8); var n: UInt32 = 0
        CGGetOnlineDisplayList(8, &ids, &n)
        return ids.prefix(Int(n)).first { CGDisplayIsBuiltin($0) != 0 }
    }
    private static var onceki: Float?

    static func parlaklik(_ v: Float) {
        guard let id = dahili, let yaz = islev("DisplayServicesSetBrightness", Yaz.self) else { return }
        if v == 0, onceki == nil {
            var simdi: Float = 0
            if islev("DisplayServicesGetBrightness", Oku.self)?(id, &simdi) == 0, simdi > 0.05 { onceki = simdi }
        }
        if v > 0 { onceki = nil }
        _ = yaz(id, v)
    }
    /// Bir sahne ekranı karartmışsa eski parlaklığına döndürür.
    static func geriAc() { if let v = onceki { parlaklik(v) } }
}

/// Uyandırma sözü beklenirken Mac boşta kaldığı için uyumasın (ekran kapanabilir).
enum Uyku {
    private static var no: IOPMAssertionID = 0
    static func engelle(_ a: Bool) {
        if a, no == 0 {
            IOPMAssertionCreateWithName(kIOPMAssertionTypePreventUserIdleSystemSleep as CFString, IOPMAssertionLevel(kIOPMAssertionLevelOn),
                                        "Çırak uyandırma sözünü bekliyor" as CFString, &no)
        } else if !a, no != 0 { IOPMAssertionRelease(no); no = 0 }
    }
}

/// Menü çubuğundaki kepli yüz. Çizgiler gorsel/logo ile aynı; tek renk olduğu için açık ve koyu çubukta kendisi uyum sağlar.
func menuSimgesi() -> NSImage {
    let nokta: CGFloat = 20, kat: CGFloat = 3, boy = Int(nokta * kat)
    let g = CGContext(data: nil, width: boy, height: boy, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(),
                      bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    let s = CGFloat(boy) / 830  // şekil 1092'lik karede x 230–1025, y 140–950 arasında
    g.translateBy(x: 0, y: CGFloat(boy)); g.scaleBy(x: s, y: -s); g.translateBy(x: -213, y: -130)

    func p(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: x, y: y) }
    let balon = CGRect(x: 547.6 - 296, y: 621.2 - 296, width: 592, height: 592), kuyruk = CGMutablePath()
    kuyruk.move(to: p(346, 838)); kuyruk.addLine(to: p(335, 911)); kuyruk.addCurve(to: p(380, 936), control1: p(332, 938), control2: p(359, 949))
    kuyruk.addLine(to: p(470, 880)); kuyruk.addLine(to: p(400, 780)); kuyruk.closeSubpath()
    let kep = CGMutablePath()
    kep.move(to: p(241, 498))
    for (a, b, c) in [(p(234, 322), p(354, 172), p(546, 170)), (p(722, 172), p(842, 286), p(855, 441)), (p(948, 452), p(1020, 484), p(1020, 526)),
                      (p(1020, 562), p(964, 569), p(905, 553)), (p(690, 501), p(462, 501), p(296, 547)), (p(262, 556), p(243, 541), p(241, 498))] {
        kep.addCurve(to: c, control1: a, control2: b)
    }
    kep.closeSubpath()

    g.setFillColor(.black); g.setStrokeColor(.black)
    g.fillEllipse(in: balon); g.addPath(kuyruk); g.fillPath()
    g.setBlendMode(.clear)
    for x in [440.0, 623.0] { g.addPath(CGPath(roundedRect: CGRect(x: x, y: 612, width: 68, height: 126), cornerWidth: 34, cornerHeight: 34, transform: nil)) }
    g.fillPath()
    g.addPath(kep); g.setLineWidth(80); g.setLineJoin(.round); g.drawPath(using: .fillStroke)
    g.setBlendMode(.normal)
    g.addPath(kep); g.fillPath()
    let img = NSImage(cgImage: g.makeImage()!, size: NSSize(width: nokta, height: nokta))
    img.isTemplate = true
    return img
}
