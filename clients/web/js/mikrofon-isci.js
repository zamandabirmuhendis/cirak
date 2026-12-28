/* Mikrofon sesini 16 kHz, 16 bit parçalara çevirir (AudioWorklet, ayrı iş parçacığında çalışır). */
class Mikrofon extends AudioWorkletProcessor {
  constructor() { super(); this.oran = sampleRate / 16000; this.yer = 0; this.toplam = 0; this.say = 0; this.cikan = new Int16Array(1280); this.n = 0; }
  process([[x]]) {
    if (!x) return true;
    for (const v of x) {  // aradaki örneklerin ortalaması: basit ama tiz gürültüyü katlamaz
      this.toplam += v; this.say++; this.yer++;
      if (this.yer < this.oran) continue;
      this.yer -= this.oran;
      this.cikan[this.n++] = Math.max(-1, Math.min(1, this.toplam / this.say)) * 32767;
      this.toplam = this.say = 0;
      if (this.n === this.cikan.length) { this.port.postMessage(this.cikan.slice().buffer); this.n = 0; }
    }
    return true;
  }
}
registerProcessor("mikrofon", Mikrofon);
