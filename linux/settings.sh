#!/usr/bin/env bash
# Bash Strict Mode: http://redsymbol.net/articles/unofficial-bash-strict-mode/
set -euo pipefail
IFS=$'\n\t'

# How to use defcon to view setting
# https://askubuntu.com/questions/971067/how-can-i-script-the-settings-made-by-gnome-tweak-tool
# use `dconf watch / | tee linux/dconf-output.txt` to record settings changes
# convert from 
#   before:
#       /org/gnome/shell/extensions/auto-move-windows/application-list
#         ['org.gnome.Terminal.desktop:9']
#   after:
#       gsettings set org.gnome.shell.extensions.auto-move-windows application-list "['org.gnome.Terminal.desktop:9']"
#
# sometimes gsettings throws the error `No such schema` and I've had to use `dconf write`
#
# some useful commands:
#   - dconf watch / | tee linux/dconf-output.txt
#   - dconf dump /
#   - gsettings list-recursively

# Disable unused or conflicting keyboard shortcuts
gsettings set org.gnome.mutter.wayland.keybindings restore-shortcuts "@as []"
gsettings set com.canonical.unity.settings-daemon.plugins.media-keys screenreader ''
gsettings set com.canonical.unity.settings-daemon.plugins.media-keys video-out '' # (conflicts with screen reader)
gsettings set com.canonical.unity.settings-daemon.plugins.media-keys logout ''
gsettings set com.canonical.unity.settings-daemon.plugins.media-keys screencast ''
gsettings set com.canonical.unity.settings-daemon.plugins.media-keys screensaver ''
gsettings set com.canonical.unity.settings-daemon.plugins.media-keys screenshot-clip ''
gsettings set com.canonical.unity.settings-daemon.plugins.media-keys terminal ''

# attempt to remove the overlay key
gsettings set org.gnome.mutter overlay-key ""

# Raycast/Spotlight: hold space (Ctrl under keyd) and tap right Alt (taps a space) = Ctrl+Space,
# the same keys as Cmd+Space on the Mac. Opens the overview, which searches apps, files and settings.
gsettings set org.gnome.shell.keybindings toggle-overview "['<Control>space']"
# Super+A would steal left-Alt+A (Ctrl+A, line start) in kitty
gsettings set org.gnome.shell.keybindings toggle-application-view "@as []"

# Textbox keyboard shortcuts
# it's also possible to customize if needed https://askubuntu.com/questions/124815/how-do-i-enable-emacs-keybindings-in-apps-such-as-google-chrome
# TODO: switch back to Emacs after figuring out how to customize it
gsettings set org.gnome.desktop.interface gtk-key-theme "default"

# Screen Shots
# Mac's Cmd+Shift+3/4/5 is held-space+Shift+3/4/5 under keyd, which is Ctrl+Shift+3/4/5.
# GNOME saves to ~/Pictures/Screenshots and also copies to the clipboard.
gsettings set org.gnome.shell.keybindings screenshot "['<Control><Shift>3', '<Control><Alt>e']"
gsettings set org.gnome.shell.keybindings screenshot-window "@as []"
gsettings set org.gnome.shell.keybindings show-screen-recording-ui "['<Control><Alt>t']"
gsettings set org.gnome.shell.keybindings show-screenshot-ui "['<Control><Shift>4', '<Control><Shift>5', '<Control><Alt>r']"

# access settings and quick settings
gsettings set org.gnome.shell.keybindings toggle-quick-settings "['<Super>comma']"
gsettings set org.gnome.settings-daemon.plugins.media-keys control-center "['<Shift><Super>comma']"

# Dark mode. theme-watch.service passes changes on to vim and zsh; kitty follows GNOME itself.
gsettings set org.gnome.desktop.interface color-scheme prefer-dark
gsettings set org.gnome.desktop.interface gtk-theme Yaru-dark

# lock screen
gsettings set org.gnome.settings-daemon.plugins.media-keys screensaver "['<Control><Alt>l']"


##########################
## Switching Workspaces ##
##########################

# remove default <Super>+num to application 
gsettings set org.gnome.shell.extensions.dash-to-dock hot-keys false
function remove_dock_keybindings() {
    gsettings set org.gnome.shell.keybindings "switch-to-application-$1" "@as []"
    gsettings set org.gnome.shell.keybindings "open-new-window-application-$1" "@as []"
}
for i in {1..9} ; do
    remove_dock_keybindings $i
done
# remove default switch workspace left and right
gsettings set org.gnome.desktop.wm.keybindings switch-to-workspace-left "@as []"
gsettings set org.gnome.desktop.wm.keybindings switch-to-workspace-right "@as []"

# add <Super>+num workspace bindings
function set_numbered_workspace_keybindings() {
    gsettings set org.gnome.desktop.wm.keybindings "switch-to-workspace-$1" "['<Super>$2']"
    gsettings set org.gnome.desktop.wm.keybindings "move-to-workspace-$1" "['<Shift><Super>$2']"
}
set_numbered_workspace_keybindings 10 0
for i in {1..9} ; do
    set_numbered_workspace_keybindings $i $i
done

# auto move windows to workspaces
dconf write "/org/gnome/shell/enabled-extensions" "['ding@rastersoft.com', 'ubuntu-dock@ubuntu.com', 'tiling-assistant@ubuntu.com', 'auto-move-windows@gnome-shell-extensions.gcampax.github.com', 'swap-finger-gestures-3-4@0verwritten.github.com']"
# 10 fixed workspaces, like the Mac spaces
gsettings set org.gnome.mutter dynamic-workspaces false
gsettings set org.gnome.desktop.wm.preferences num-workspaces 10
# auto-move-windows comes from `sudo apt install gnome-shell-extensions`; needs a re-login the first time
# same spaces as macOS/yabairc: 2 browser, 4 IDE, 5 DataGrip, 6 music, 8 Slack, 9 terminal
dconf write "/org/gnome/shell/extensions/auto-move-windows/application-list" "['google-chrome.desktop:2', 'com.google.Chrome.desktop:2', 'firefox_firefox.desktop:2', 'firefox-devedition.desktop:2', 'vivaldi-stable.desktop:2', 'brave-browser.desktop:2', 'com.brave.Browser.desktop:2', 'code.desktop:4', 'jetbrains-toolbox.desktop:4', 'spotify_spotify.desktop:6', 'slack.desktop:8', 'kitty.desktop:9', 'org.gnome.Ptyxis.desktop:9', 'org.gnome.Terminal.desktop:9', 'signal-desktop.desktop:10']"

##########################################
## Window Management ##
##########################################

gsettings set org.gnome.desktop.wm.keybindings close "['<Super>q']"
gsettings set org.gnome.desktop.wm.keybindings maximize "['<Control><Alt>Up']"
gsettings set org.gnome.desktop.wm.keybindings toggle-fullscreen "['<Control><Alt>f']"

# Tab through windows

# windows in a application group
gsettings set org.gnome.desktop.wm.keybindings switch-group "['<Shift><Super>h', '<Super>grave']"
gsettings set org.gnome.desktop.wm.keybindings switch-group-backward "['<Shift><Super>l', '<Shift><Super>grave']"
gsettings set org.gnome.desktop.wm.keybindings cycle-group "@as []"
gsettings set org.gnome.desktop.wm.keybindings cycle-group-backward "@as []"
# windows through windows in a workspace
gsettings set org.gnome.shell.app-switcher current-workspace-only true
gsettings set org.gnome.desktop.wm.keybindings switch-windows "['<Super>h', '<Super>Tab']"
gsettings set org.gnome.desktop.wm.keybindings switch-windows-backward "['<Super>l', '<Shift><Super>Tab']"
gsettings set org.gnome.desktop.wm.keybindings cycle-windows "@as []"
gsettings set org.gnome.desktop.wm.keybindings cycle-windows-backward "@as []"

# Tiling

# tile left and right keybindings
gsettings set org.gnome.shell.extensions.tiling-assistant tile-left-half "['<Control><Alt>Left']"
gsettings set org.gnome.shell.extensions.tiling-assistant tile-right-half "['<Control><Alt>Right']"

# behaviour when repeating a keybinding
gsettings set org.gnome.shell.extensions.tiling-assistant dynamic-keybinding-behavior 0
# tool to pick other window for split
gsettings set org.gnome.shell.extensions.tiling-assistant enable-tiling-popup false
# gap around outside
gsettings set org.gnome.shell.extensions.tiling-assistant single-screen-gap 0

gsettings set org.gnome.shell.extensions.tiling-assistant active-window-hint 1
gsettings set org.gnome.shell.extensions.tiling-assistant default-move-mode 0
gsettings set org.gnome.shell.extensions.tiling-assistant import-layout-examples false

# Remove default keybindings
gsettings set org.gnome.shell.extensions.tiling-assistant activate-layout0 "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant activate-layout1 "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant activate-layout2 "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant auto-tile "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant center-window "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant debugging-free-rects "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant debugging-show-tiled-rects "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant restore-window "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant search-popup-layout "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant tile-bottom-half "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant tile-bottomleft-quarter "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant tile-bottomright-quarter "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant tile-edit-mode "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant tile-maximize "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant tile-maximize-horizontally "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant tile-maximize-vertically "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant tile-top-half "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant tile-top-half-ignore-ta "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant tile-topleft-quarter "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant tile-topright-quarter "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant toggle-always-on-top "@as []"
gsettings set org.gnome.shell.extensions.tiling-assistant toggle-tiling-popup "@as []"

##############################
## Custom shortcuts         ##
##############################
kb_root=/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings
function set_custom_keybinding() {
    local schema="org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:$kb_root/$1/"
    gsettings set "$schema" name "$2"
    gsettings set "$schema" command "$3"
    gsettings set "$schema" binding "$4"
}
gsettings set org.gnome.settings-daemon.plugins.media-keys custom-keybindings \
    "['$kb_root/read-selected-text/', '$kb_root/1password-quick-access/', '$kb_root/1password/']"

# Physical left Alt is Super under linux/keyd/default.conf, so left Alt+` is <Super>grave.
# Super+grave is taken off switch-group above so it can be used here.
gsettings set org.gnome.desktop.wm.keybindings switch-group "['<Shift><Super>h']"
set_custom_keybinding read-selected-text 'Speak selected text' "$HOME/.local/bin/read-selected-text" '<Super>grave'

# Held space is Ctrl, so these are space+\ and shift+space+\. GNOME runs 1Password's own
# commands because 1Password's built-in shortcuts can register with a blank key on Wayland.
# Leave those unset in 1Password: two owners of one key conflict.
set_custom_keybinding 1password-quick-access '1Password Quick Access' '1password --quick-access' '<Control>backslash'
set_custom_keybinding 1password '1Password' '1password --toggle' '<Control><Shift>backslash'
