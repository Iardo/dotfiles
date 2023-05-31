#!/usr/bin/env bash

# The screen is 4K with Xft.dpi 192, SWT draws the icons at 1x unless GDK_SCALE is set.
# GDK_DPI_SCALE halves the text so it is not scaled twice, and dmenu runs this from the PATH, where ~/.local/bin comes before /usr/bin.
export GDK_SCALE=2
export GDK_DPI_SCALE=0.5

# The Uaihu theme is a bundle in this folder, osgi.bundles replaces the one of config.ini so the configurator is listed again.
# exclusiveInstallation=false stops the configurator from uninstalling the theme, as it is not in its bundles.info.
install_dir=/usr/share/dbeaver-ce
theme_dir="$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/theme"
configurator="$(ls "$install_dir"/plugins/org.eclipse.equinox.simpleconfigurator_*.jar)"
export JAVA_TOOL_OPTIONS="-Dosgi.bundles=reference:file:${configurator}@1:start,reference:file:${theme_dir}@4:start -Dorg.eclipse.equinox.simpleconfigurator.exclusiveInstallation=false"

exec /usr/bin/dbeaver "$@"
