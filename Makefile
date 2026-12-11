UUID = smooth-overview-exit@gdndzzk.github.io
INSTALL_DIR = $(HOME)/.local/share/gnome-shell/extensions/$(UUID)
BUNDLE = $(UUID).shell-extension.zip

.PHONY: pack install uninstall clean

pack:
	gnome-extensions pack --force --extra-source=LICENSE .

install: pack
	gnome-extensions install --force $(BUNDLE)

uninstall:
	gnome-extensions uninstall $(UUID)

clean:
	rm -f $(BUNDLE)
