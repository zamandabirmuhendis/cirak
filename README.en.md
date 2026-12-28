<p align="center"><img src="clients/web/icons/icon-192.png" width="96" alt="Çırak logo"></p>

<h1 align="center">Çırak</h1>

<p align="center"><b>A personal voice assistant that speaks Turkish and runs on your own computer.</b><br>No subscription. Your conversations stay at home.</p>

*Çırak* (say "chuh-RAHK") means *apprentice*. The interface, the voice pipeline and the documentation are Turkish; this page is a short summary.

- **Voice and text.** Say the wake word (any word you like, no training needed) or just type.
- **Smart home.** Tuya / Smart Life plugs over the local network, anything in Home Assistant, and any device with an HTTP address.
- **Scenes, reminders, memory.** You can read, edit and delete everything it remembers.
- **Extensible.** A new skill is one Python file; a new device brand is one class.
- **Your own model and voice.** Pick any `.gguf` model, add any Piper voice, or train your own voice with the included notebook.

## Install

**On your computer** (8 GB RAM, about 5 GB of disk; Apple silicon Mac or Windows): download the `.dmg` (Mac) or `.exe` (Windows) from [Releases](https://github.com/zamandabirmuhendis/cirak/releases/latest), install and open it. Çırak guides you through the rest. The installers are not notarized or code-signed yet, so the system will warn you on first launch.

**On a Jetson Orin Nano 8 GB** (JetPack 6):

```bash
git clone https://github.com/zamandabirmuhendis/cirak ~/cirak && ~/cirak/deploy/jetson/install.sh
```

## Status

Version 0.5. Developed on a Mac; Windows has not been tried on a real machine yet. Issues and pull requests are welcome in Turkish or English.

## License

Code: [Apache-2.0](LICENSE). Models and voices keep their own licenses, see [NOTICE](NOTICE). For the optional Bilge-9B model: Built with Bilge — https://bilge.gov.tr/license. Built by the Zamanda Bir Mühendis channel, with much of the code written together with Claude.
