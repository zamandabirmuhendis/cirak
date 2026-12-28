import AVFoundation
import Carbon.HIToolbox
import Cocoa
import ServiceManagement
import UserNotifications
import WebKit

/// Menü çubuğu uygulamalarında ⌘C, ⌘V gibi kısayollar menüden her zaman çalışmaz; burada doğrudan işlenir.
final class ArayuzGorunumu: WKWebView {
    /// Son fare basışı: arayüz "buradan sürükle" derse pencere bununla taşınır.
    private(set) var sonBasis: NSEvent?
    override func mouseDown(with e: NSEvent) { sonBasis = e; super.mouseDown(with: e) }

    override func performKeyEquivalent(with e: NSEvent) -> Bool {
        let tus = e.modifierFlags.intersection(.deviceIndependentFlagsMask)
        if e.type == .keyDown, tus.contains(.command), let k = e.charactersIgnoringModifiers?.lowercased() {
            let is_: Selector? = switch (k, tus.contains(.shift)) {
            case ("v", false): #selector(NSText.paste(_:))
            case ("c", false): #selector(NSText.copy(_:))
            case ("x", false): #selector(NSText.cut(_:))
            case ("a", false): #selector(NSText.selectAll(_:))
            case ("z", false): Selector(("undo:"))
            case ("z", true): Selector(("redo:"))
            default: nil
            }
            if let is_, NSApp.sendAction(is_, to: nil, from: self) { return true }
        }
        return super.performKeyEquivalent(with: e)
    }
}

final class Uygulama: NSObject, NSApplicationDelegate, NSWindowDelegate, WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandler,
                      AVSpeechSynthesizerDelegate, UNUserNotificationCenterDelegate {
    private lazy var adres = URL(string: "http://127.0.0.1:\(ArayuzSunucusu.kapi)/index.html" + (yerel.var_ ? "?paket=1" : ""))!
    private let yerel = YerelSunucu()
    private var cubuk: NSStatusItem!, pencere: NSWindow!, gorunum: ArayuzGorunumu!
    private var sunucu: ArayuzSunucusu?, kisayol: EventHotKeyRef?
    private let mikrofon = Mikrofon()
    private let okuyucu = AVSpeechSynthesizer()
    private var okunan: AVSpeechUtterance?

    func applicationDidFinishLaunching(_ n: Notification) {
        if let web = Bundle.main.resourceURL?.appendingPathComponent("web") {
            sunucu = ArayuzSunucusu(kok: web)
            do { try sunucu?.baslat() } catch { kayit("arayüz sunucusu açılamadı: \(error)") }
        }
        if !UserDefaults.standard.bool(forKey: "baskaCihaz") { yerel.baslat() }
        okuyucu.delegate = self
        UNUserNotificationCenter.current().delegate = self
        mikrofon.olay = { [weak self] in self?.ilet($0) }
        menuKur(); pencereKur(); cubukKur(); kisayolKur()
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) { self.yukle(); self.goster() }
    }
    func applicationWillTerminate(_ n: Notification) { yerel.durdur() }
    func applicationShouldHandleReopen(_ a: NSApplication, hasVisibleWindows v: Bool) -> Bool { goster(); return false }

    // MARK: Pencere

    private func pencereKur() {
        let ayar = WKWebViewConfiguration()
        ayar.userContentController.add(self, name: "cirak")
        ayar.mediaTypesRequiringUserActionForPlayback = []
        gorunum = ArayuzGorunumu(frame: .zero, configuration: ayar)
        gorunum.navigationDelegate = self; gorunum.uiDelegate = self
        let e = NSScreen.main?.visibleFrame ?? NSRect(x: 0, y: 0, width: 1440, height: 900)
        pencere = NSWindow(contentRect: NSRect(x: 0, y: 0, width: min(1180, e.width * 0.85), height: min(780, e.height * 0.85)),
                           styleMask: [.titled, .closable, .resizable, .miniaturizable, .fullSizeContentView], backing: .buffered, defer: false)
        pencere.title = "Çırak"
        pencere.titlebarAppearsTransparent = true; pencere.titleVisibility = .hidden
        pencere.contentView = gorunum; pencere.isReleasedWhenClosed = false; pencere.delegate = self
        pencere.collectionBehavior = [.moveToActiveSpace, .fullScreenPrimary]
        pencere.minSize = NSSize(width: 400, height: 560)
        pencere.center(); pencere.setFrameAutosaveName("Cirak")
    }
    @objc private func yukle() { gorunum.load(URLRequest(url: adres, cachePolicy: .reloadIgnoringLocalCacheData)) }
    private func goster() { NSApp.activate(ignoringOtherApps: true); pencere.makeKeyAndOrderFront(nil) }
    @objc private func acKapat() { if pencere.isVisible && pencere.isKeyWindow { pencere.orderOut(nil) } else { goster() } }
    @objc private func konus() { goster(); js("CirakNative.hotkey()") }
    func windowShouldClose(_ w: NSWindow) -> Bool { w.orderOut(nil); return false }  // kapatınca menü çubuğunda beklemeye devam eder

    private func js(_ kod: String) { gorunum.evaluateJavaScript("window.CirakNative && \(kod)") }

    // Arayüzün dışına çıkan bağlantılar tarayıcıda açılır.
    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let u = a.request.url, a.targetFrame?.isMainFrame != false, !(u.host == adres.host && u.port == adres.port), u.scheme != "about" else {
            decisionHandler(.allow); return
        }
        if ["http", "https"].contains(u.scheme) { NSWorkspace.shared.open(u) }
        decisionHandler(.cancel)
    }

    /// Arayüzdeki "Dosya seç" düğmesi (ses ekleme, sahne müziği).
    func webView(_ w: WKWebView, runOpenPanelWith p: WKOpenPanelParameters, initiatedByFrame f: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void) {
        let s = NSOpenPanel()
        s.allowsMultipleSelection = p.allowsMultipleSelection; s.canChooseDirectories = false
        s.beginSheetModal(for: pencere) { completionHandler($0 == .OK ? s.urls : nil) }
    }

    // MARK: Menü çubuğu

    private func cubukKur() {
        cubuk = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
        guard let d = cubuk.button else { return }
        d.image = menuSimgesi(); d.toolTip = "Çırak (⌥ Boşluk)"; d.setAccessibilityLabel("Çırak")
        d.action = #selector(cubukTiklandi); d.target = self
        d.sendAction(on: [.leftMouseUp, .rightMouseUp])
    }
    private func durumGoster(_ hal: String) {
        guard let d = cubuk.button else { return }
        d.contentTintColor = hal == "listen" ? .systemOrange : hal == "error" ? .systemRed : nil  // turuncu: şu an dinliyor
        d.appearsDisabled = hal == "off"                                                           // soluk: gizlilik modu
    }
    @objc private func cubukTiklandi() {
        guard NSApp.currentEvent?.type == .rightMouseUp else { acKapat(); return }
        let m = NSMenu()
        for (ad, is_) in [("Aç / Kapat   ⌥ Boşluk", #selector(acKapat)), ("Konuş", #selector(konus)), ("Yeniden yükle", #selector(yukle)),
                          ("Çırak klasörünü aç", #selector(klasoruAc))] {
            m.addItem(withTitle: ad, action: is_, keyEquivalent: "").target = self
        }
        let b = m.addItem(withTitle: "Mac açılınca başlat", action: #selector(acilistaBaslat), keyEquivalent: "")
        b.target = self; b.state = SMAppService.mainApp.status == .enabled ? .on : .off
        m.addItem(.separator())
        m.addItem(withTitle: "Çırak'tan çık", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "")
        cubuk.menu = m; cubuk.button?.performClick(nil); cubuk.menu = nil
    }
    @objc private func klasoruAc() { NSWorkspace.shared.open(destekKlasoru) }
    @objc private func acilistaBaslat() {
        do { SMAppService.mainApp.status == .enabled ? try SMAppService.mainApp.unregister() : try SMAppService.mainApp.register() }
        catch { kayit("açılışta başlatma ayarlanamadı: \(error)"); SMAppService.openSystemSettingsLoginItems() }
    }

    private func menuKur() {
        let ana = NSMenu()
        func bolum(_ ad: String, _ ogeler: [(String, Selector, String)?]) {
            let m = NSMenu(title: ad)
            for o in ogeler { if let (ad, is_, tus) = o { m.addItem(withTitle: ad, action: is_, keyEquivalent: tus) } else { m.addItem(.separator()) } }
            let oge = NSMenuItem(); oge.submenu = m; ana.addItem(oge)
        }
        bolum("Çırak", [("Çırak'ı Gizle", #selector(NSApplication.hide(_:)), "h"), ("Çırak'tan Çık", #selector(NSApplication.terminate(_:)), "q")])
        bolum("Düzen", [("Geri Al", Selector(("undo:")), "z"), ("Yinele", Selector(("redo:")), "Z"), nil, ("Kes", #selector(NSText.cut(_:)), "x"),
                        ("Kopyala", #selector(NSText.copy(_:)), "c"), ("Yapıştır", #selector(NSText.paste(_:)), "v"),
                        ("Tümünü Seç", #selector(NSText.selectAll(_:)), "a")])
        bolum("Pencere", [("Kapat", #selector(NSWindow.performClose(_:)), "w"), ("Küçült", #selector(NSWindow.performMiniaturize(_:)), "m"),
                          ("Tam Ekran", #selector(NSWindow.toggleFullScreen(_:)), "f")])
        ana.items.last?.submenu?.items.last?.keyEquivalentModifierMask = [.command, .control]
        NSApp.mainMenu = ana
    }

    /// ⌥ Boşluk her uygulamadayken pencereyi açar ya da kapatır. Erişilebilirlik izni istemez.
    private func kisayolKur() {
        var tur = EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed))
        InstallEventHandler(GetApplicationEventTarget(), { _, _, ben in
            guard let ben else { return noErr }
            let u = Unmanaged<Uygulama>.fromOpaque(ben).takeUnretainedValue()
            DispatchQueue.main.async { u.acKapat() }
            return noErr
        }, 1, &tur, Unmanaged.passUnretained(self).toOpaque(), nil)
        RegisterEventHotKey(UInt32(kVK_Space), UInt32(optionKey), EventHotKeyID(signature: 0x4352_414B, id: 1), GetApplicationEventTarget(), 0, &kisayol)
    }

    // MARK: Arayüzle köprü (öteki ucu clients/web/js/kulak.js ve ses.js)

    private func ilet(_ json: String) {
        if !pencere.isVisible, json.contains(#""t": "wake""#) || json.contains(#""t":"wake""#) { NSSound(named: "Tink")?.play(); goster() }
        js("CirakNative.event(\(json))")
    }

    func userContentController(_ c: WKUserContentController, didReceive ileti: WKScriptMessage) {
        guard ileti.frameInfo.isMainFrame, let m = ileti.body as? [String: Any], let cmd = m["cmd"] as? String else { return }
        switch cmd {
        case "config":
            let ev = m["server"] as? String ?? "", baska = !ev.isEmpty && !ev.contains("//127.0.0.1") && !ev.contains("//localhost")
            UserDefaults.standard.set(baska, forKey: "baskaCihaz")  // evdeki cihaza bağlıysa buradaki sunucu boşuna çalışmasın
            if baska { DispatchQueue.global().async { self.yerel.durdur() } } else { yerel.baslat() }
            mikrofon.ayarla(sunucu: m["server"] as? String ?? "", jeton: m["token"] as? String ?? "", uyandirma: m["wake"] as? Bool ?? false)
        case "listen": mikrofon.dinle()
        case "stopListen": mikrofon.bitir()
        case "cancelListen": mikrofon.vazgec()
        case "mute": mikrofon.sustur = m["on"] as? Bool ?? false
        case "wake": Ekran.geriAc()
        case "orb": durumGoster(m["mode"] as? String ?? "idle")
        case "scene": (m["actions"] as? [String] ?? []).forEach(sahneIsi)
        case "say": oku(m["text"] as? String ?? "", hiz: (m["rate"] as? NSNumber)?.floatValue ?? 1)
        case "stopSay": okunan = nil; okuyucu.stopSpeaking(at: .immediate)
        case "dragWindow": if let e = gorunum.sonBasis, NSEvent.pressedMouseButtons & 1 == 1 { pencere.performDrag(with: e) }
        case "zoomWindow": pencere.zoom(nil)
        case "notify": bildir(m["text"] as? String ?? "")
        default: break
        }
    }

    // MARK: Sesli okuma

    /// Mac'in Türkçe sesi. Sistem Ayarları'ndan daha iyi bir ses indirilmişse o seçilir.
    private func oku(_ yazi: String, hiz: Float) {
        guard !yazi.isEmpty else { js("CirakNative.sayDone()"); return }
        let u = AVSpeechUtterance(string: yazi)
        u.voice = AVSpeechSynthesisVoice.speechVoices().filter { $0.language.hasPrefix("tr") }.max { $0.quality.rawValue < $1.quality.rawValue }
        u.rate = min(AVSpeechUtteranceMaximumSpeechRate, AVSpeechUtteranceDefaultSpeechRate * min(1.6, max(0.6, hiz)))
        okunan = u
        okuyucu.speak(u)
    }
    func speechSynthesizer(_ s: AVSpeechSynthesizer, didFinish u: AVSpeechUtterance) {
        DispatchQueue.main.async { if u === self.okunan { self.okunan = nil; self.js("CirakNative.sayDone()") } }
    }

    // MARK: Sahneler ve bildirimler

    private func sahneIsi(_ ad: String) {
        switch ad {
        case "parlaklik_max": Ekran.parlaklik(1)
        case "parlaklik_min": Ekran.parlaklik(0)
        case "tam_ekran": goster(); if !pencere.styleMask.contains(.fullScreen) { pencere.toggleFullScreen(nil) }
        case "uygulamayi_kapat":  // yalnız pencere kapanır; uyandırma sözü çalışmaya devam eder
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) {
                if self.pencere.styleMask.contains(.fullScreen) { self.pencere.toggleFullScreen(nil) }
                self.pencere.orderOut(nil)
            }
        default: break
        }
    }

    private func bildir(_ yazi: String) {
        guard !pencere.isKeyWindow else { return }
        let m = UNUserNotificationCenter.current()
        m.requestAuthorization(options: [.alert, .sound]) { izin, _ in  // izin ilk bildirimde sorulur
            guard izin else { return }
            let i = UNMutableNotificationContent(); i.title = "Çırak"; i.body = yazi; i.sound = .default
            m.add(UNNotificationRequest(identifier: UUID().uuidString, content: i, trigger: nil))
        }
    }
    func userNotificationCenter(_ c: UNUserNotificationCenter, willPresent n: UNNotification) async -> UNNotificationPresentationOptions { [.banner, .sound] }
    func userNotificationCenter(_ c: UNUserNotificationCenter, didReceive r: UNNotificationResponse) async { await MainActor.run { self.goster() } }
}
