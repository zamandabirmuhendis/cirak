// Çırak'ın Mac uygulaması. Menü çubuğunda durur; arayüzü açar, sesi dinleyip Çırak'a iletir, cevabı okur.
//
//   Uygulama.swift        pencere, menü çubuğu, arayüzle konuşan köprü
//   Mikrofon.swift        mikrofonu 16 kHz sese çevirip Çırak'a gönderir
//   ArayuzSunucusu.swift  arayüz dosyalarını (Resources/web) yalnız bu bilgisayara sunar
//   YerelSunucu.swift     kurulum dosyasıyla gelen sunucuyu açar ve kapatır
//   Mac.swift             ekran parlaklığı, uyku, menü çubuğu simgesi
//
// Dil modeli ve ses tanıma Çırak'ın sunucusundadır (bu bilgisayarda ya da evdeki cihazda).
import Cocoa

let uygulama = NSApplication.shared
let temsilci = Uygulama()
uygulama.delegate = temsilci
uygulama.setActivationPolicy(.accessory)
uygulama.run()
