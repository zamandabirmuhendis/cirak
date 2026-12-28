import Foundation

/// Kurulum dosyasıyla gelen Çırak: Python ve sunucu uygulamanın içindedir (Resources/sunucu). Uygulamayla açılır, onunla kapanır.
/// Kaynaktan derlenen küçük uygulamada bu klasör yoktur; o, baslat.command ile ya da evdeki cihazda çalışan Çırak'a bağlanır.
final class YerelSunucu {
    private let kok = Bundle.main.resourceURL?.appendingPathComponent("sunucu")
    private var surec: Process?
    private var python: URL? { kok?.appendingPathComponent("python/bin/python3") }
    var var_: Bool { python.map { FileManager.default.isExecutableFile(atPath: $0.path) } ?? false }

    func baslat() {
        guard var_, let kok, surec?.isRunning != true else { return }
        let p = Process()
        p.executableURL = python
        p.arguments = ["-B", "-m", "cirak.baslat", "--tarayici-yok", "--bagli"]  // -B: imzalı uygulamanın içine dosya yazılmasın
        p.currentDirectoryURL = kok.appendingPathComponent("server")
        var ortam = ProcessInfo.processInfo.environment
        ["PYTHONHOME", "PYTHONPATH"].forEach { ortam[$0] = nil }
        ortam["PYTHONUTF8"] = "1"; ortam["PYTHONNOUSERSITE"] = "1"
        p.environment = ortam
        let gunluk = destekKlasoru.appendingPathComponent("sunucu.log")
        FileManager.default.createFile(atPath: gunluk.path, contents: nil)
        if let f = try? FileHandle(forWritingTo: gunluk) { p.standardOutput = f; p.standardError = f }
        p.standardInput = FileHandle.nullDevice
        do { try p.run(); surec = p } catch { kayit("Çırak'ın sunucusu açılamadı: \(error)") }
    }

    /// Nazikçe kapatır; dil modeli de kapansın diye biraz bekler.
    func durdur() {
        guard let p = surec, p.isRunning else { return }
        p.interrupt()
        let son = Date().addingTimeInterval(8)
        while p.isRunning, Date() < son { usleep(50_000) }
        if p.isRunning { p.terminate() }
        surec = nil
    }
}
