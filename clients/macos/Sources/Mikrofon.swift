import AVFoundation

/// Mikrofonu 16 kHz tek kanal sese çevirip Çırak'a gönderir (WS /ws/listen). Sesi tanımak Çırak'ın işidir.
///
/// Uyandırma açıksa mikrofon sürekli açıktır ve Mac boştayken uyumaz.
/// Kapalıysa mikrofon yalnız "konuş" denince açılır, söz bitince kapanır.
final class Mikrofon {
    var olay: ((String) -> Void)?  // Çırak'tan gelen JSON olaylar

    private var sunucu = "", jeton = "", uyandirma = false
    private var acik = false, bekleyenDinle = false
    private var motor = AVAudioEngine(), cevirici: AVAudioConverter?, gozcu: NSObjectProtocol?
    private var hat: URLSessionWebSocketTask?, tekrar: DispatchWorkItem?
    private let sira = DispatchQueue(label: "cirak.mikrofon")
    private var bekleyen = Data()
    private let hedef = AVAudioFormat(commonFormat: .pcmFormatInt16, sampleRate: 16000, channels: 1, interleaved: true)!

    /// Çırak düşünürken ve konuşurken doğru olur: kendi sesini duyup kendine cevap vermesin.
    var sustur = false {
        didSet { if sustur, !oldValue { gonder("cancel"); sira.async { self.bekleyen.removeAll() } } }
    }

    func ayarla(sunucu: String, jeton: String, uyandirma: Bool) {
        let ayni = sunucu == self.sunucu && jeton == self.jeton && uyandirma == self.uyandirma
        (self.sunucu, self.jeton, self.uyandirma) = (sunucu, jeton, uyandirma)
        if ayni && acik == uyandirma { return }
        kapat()
        if uyandirma { ac() }
    }

    func dinle() {
        sustur = false
        if acik { gonder("listen") } else { bekleyenDinle = true; ac() }
    }
    func bitir() { gonder("stop") }
    func vazgec() { gonder("cancel"); if !uyandirma { kapat() } }

    private func ac() {
        guard !sunucu.isEmpty else { return }
        AVCaptureDevice.requestAccess(for: .audio) { izin in
            DispatchQueue.main.async {
                guard izin else {
                    self.bekleyenDinle = false
                    self.hata("Mikrofon izni yok. Sistem Ayarları › Gizlilik ve Güvenlik › Mikrofon bölümünden Çırak'ı aç.")
                    return
                }
                guard !self.acik, self.uyandirma || self.bekleyenDinle, self.motoruAc() else { return }
                self.hattiAc()
            }
        }
    }

    private func kapat() {
        tekrar?.cancel(); acik = false; bekleyenDinle = false
        if let g = gozcu { NotificationCenter.default.removeObserver(g); gozcu = nil }
        if motor.isRunning { motor.inputNode.removeTap(onBus: 0); motor.stop() }
        hat?.cancel(with: .goingAway, reason: nil); hat = nil
        sira.async { self.bekleyen.removeAll() }
        Uyku.engelle(false)
    }

    private func yeniden(_ sn: Double) {
        kapat()
        let w = DispatchWorkItem { [weak self] in self?.ac() }
        tekrar = w; DispatchQueue.main.asyncAfter(deadline: .now() + sn, execute: w)
    }

    private func hata(_ yazi: String) {
        let j = try? JSONSerialization.data(withJSONObject: ["t": "error", "text": yazi])
        olay?(String(decoding: j ?? Data(), as: UTF8.self))
    }

    private func gonder(_ t: String) { hat?.send(.string("{\"t\":\"\(t)\"}")) { _ in } }

    private func hattiAc() {
        guard sunucu.hasPrefix("http"), var c = URLComponents(string: "ws" + sunucu.dropFirst(4) + "/ws/listen") else { return }
        c.queryItems = [URLQueryItem(name: "wake", value: uyandirma ? "1" : "0")] + (jeton.isEmpty ? [] : [URLQueryItem(name: "token", value: jeton)])
        guard let url = c.url else { return }
        let t = URLSession.shared.webSocketTask(with: url)
        hat = t; acik = true
        t.resume(); al(t)
        if bekleyenDinle { bekleyenDinle = false; gonder("listen") }
        Uyku.engelle(uyandirma)
    }

    private func al(_ t: URLSessionWebSocketTask) {
        t.receive { [weak self] sonuc in
            DispatchQueue.main.async {
                guard let self, t === self.hat else { return }
                switch sonuc {
                case .success(let m):
                    self.al(t)
                    guard case .string(let s) = m else { return }
                    self.olay?(s)
                    let tur = (try? JSONSerialization.jsonObject(with: Data(s.utf8)) as? [String: Any])?["t"] as? String
                    if !self.uyandirma, ["final", "idle", "error"].contains(tur) { self.kapat() }
                case .failure(let e):
                    kayit("bağlantı koptu: \(e.localizedDescription)")
                    self.olay?(#"{"t":"idle"}"#)
                    if self.uyandirma { self.yeniden(3) } else { self.kapat(); self.hata("Çırak'a ses gönderemedim. Bağlantıyı kontrol et.") }
                }
            }
        }
    }

    private func motoruAc() -> Bool {
        motor = AVAudioEngine()  // mikrofon değişmiş olabilir, her seferinde yeni motor
        let giris = motor.inputNode, bicim = giris.inputFormat(forBus: 0)
        guard bicim.sampleRate > 0, bicim.channelCount > 0 else {
            hata("Mikrofon bulamadım.")
            return false
        }
        cevirici = AVAudioConverter(from: bicim, to: hedef)
        giris.installTap(onBus: 0, bufferSize: 2048, format: bicim) { [weak self] b, _ in self?.cevir(b) }
        gozcu = NotificationCenter.default.addObserver(forName: .AVAudioEngineConfigurationChange, object: motor, queue: .main) { [weak self] _ in
            guard let self else { return }
            kayit("ses aygıtı değişti")
            if self.uyandirma { self.yeniden(0.5) } else { self.kapat(); self.olay?(#"{"t":"idle"}"#) }
        }
        do { motor.prepare(); try motor.start(); return true } catch {
            kayit("mikrofon açılamadı: \(error)"); hata("Mikrofon açılamadı.")
            return false
        }
    }

    private func cevir(_ b: AVAudioPCMBuffer) {
        guard let cevirici, !sustur else { return }
        let yer = AVAudioFrameCount(Double(b.frameLength) * 16000 / b.format.sampleRate) + 32
        guard let c = AVAudioPCMBuffer(pcmFormat: hedef, frameCapacity: yer) else { return }
        var verildi = false, h: NSError?
        cevirici.convert(to: c, error: &h) { _, durum in
            if verildi { durum.pointee = .noDataNow; return nil }
            verildi = true; durum.pointee = .haveData
            return b
        }
        guard h == nil, let k = c.int16ChannelData?[0], c.frameLength > 0 else { return }
        let d = Data(bytes: k, count: Int(c.frameLength) * 2)
        sira.async {
            self.bekleyen.append(d)
            while self.bekleyen.count >= 2560 {  // 80 ms
                self.hat?.send(.data(Data(self.bekleyen.prefix(2560)))) { _ in }
                self.bekleyen.removeFirst(2560)
            }
        }
    }
}
