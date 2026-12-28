# dmgbuild ayarları; build.sh --release kullanır
import os
app = defines.get("app", "build/Çırak.app")  # noqa: F821
here = os.path.dirname(os.path.abspath(globals().get("__file__", "dmg/settings.py")))
format = "UDZO"
files = [app]
symlinks = {"Uygulamalar": "/Applications"}
icon = os.path.join(app, "Contents/Resources/Cirak.icns")
background = os.path.join(here, "background.tiff")
window_rect = ((200, 160), (640, 400))
default_view = "icon-view"
show_status_bar = show_tab_view = show_toolbar = show_pathbar = show_sidebar = False
icon_size = 112
text_size = 13
icon_locations = {"Çırak.app": (165, 205), "Uygulamalar": (475, 205)}
