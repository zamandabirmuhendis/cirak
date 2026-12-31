# dmgbuild ayarları; build.sh --release kullanır
import os
import unicodedata
app = defines.get("app", "build/Çırak.app")  # noqa: F821
here = os.path.dirname(os.path.abspath(globals().get("__file__", "dmg/settings.py")))
format = "UDZO"
files = [app]
symlinks = {"Uygulamalar": "/Applications"}
icon = os.path.join(app, "Contents/Resources/Cirak.icns")
background = os.path.join(here, "background.tiff")
window_rect = ((200, 160), (640, 428))   # resim 400; başlık çubuğu 28 piksel yer kaplar, yoksa alttaki uyarı satırı kesilir
default_view = "icon-view"
show_status_bar = show_tab_view = show_toolbar = show_pathbar = show_sidebar = False
icon_size = 112
text_size = 13
# disk dosya adını ayrışık (NFD) tutar; bitişik "Ç" ile yazılan yer kaydı eşleşmez, simge köşeye kaçar
icon_locations = {unicodedata.normalize("NFD", "Çırak.app"): (165, 205), "Uygulamalar": (475, 205)}
