import Foundation
import Network

/// Arayüz dosyalarını 127.0.0.1'de sunar. Başka bilgisayarlar göremez; yalnız okunur dosyalar vardır.
final class ArayuzSunucusu {
    static let kapi: UInt16 = 47800  // server/cirak/auth.py bu adresi tanır
    private let kok: String
    private var dinleyici: NWListener?
    private static let turler = ["html": "text/html; charset=utf-8", "js": "text/javascript; charset=utf-8", "css": "text/css; charset=utf-8",
                                 "svg": "image/svg+xml", "png": "image/png", "woff2": "font/woff2", "webmanifest": "application/manifest+json"]

    init(kok: URL) { self.kok = kok.standardizedFileURL.path }

    func baslat() throws {
        let p = NWParameters.tcp
        p.requiredLocalEndpoint = .hostPort(host: "127.0.0.1", port: NWEndpoint.Port(rawValue: Self.kapi)!)
        p.allowLocalEndpointReuse = true
        let d = try NWListener(using: p)
        d.newConnectionHandler = { [weak self] c in self?.karsila(c) }
        d.stateUpdateHandler = { if case .failed(let e) = $0 { kayit("arayüz sunucusu açılamadı: \(e)") } }
        d.start(queue: .global())
        dinleyici = d
    }

    private func karsila(_ c: NWConnection) {
        c.start(queue: .global())
        c.receive(minimumIncompleteLength: 1, maximumLength: 16384) { [weak self] veri, _, _, _ in
            guard let self, let veri, let satir = String(decoding: veri, as: UTF8.self).split(separator: "\r\n").first else { c.cancel(); return }
            let parca = satir.split(separator: " ")
            var yol = parca.count > 1 ? String(parca[1].prefix { $0 != "?" }) : "/"
            if yol.hasSuffix("/") { yol += "index.html" }
            let dosya = URL(fileURLWithPath: self.kok + (yol.removingPercentEncoding ?? yol)).standardizedFileURL
            var durum = "404 Not Found", tur = "text/plain; charset=utf-8", govde = Data("Yok".utf8)
            if parca.first == "GET", dosya.path.hasPrefix(self.kok + "/"), let d = try? Data(contentsOf: dosya) {
                durum = "200 OK"; govde = d; tur = Self.turler[dosya.pathExtension] ?? "application/octet-stream"
            }
            let bas = "HTTP/1.1 \(durum)\r\nContent-Type: \(tur)\r\nContent-Length: \(govde.count)\r\nCache-Control: no-cache\r\n"
                + "X-Content-Type-Options: nosniff\r\nConnection: close\r\n\r\n"
            c.send(content: Data(bas.utf8) + govde, completion: .contentProcessed { _ in c.cancel() })
        }
    }
}
