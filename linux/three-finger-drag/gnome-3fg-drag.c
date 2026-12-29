// Turn on libinput's built-in three-finger drag in GNOME Shell.
//
// GNOME 50 has no setting for it, but libinput (>= 1.28 API) supports it and
// only the compositor can switch it on. This library is preloaded into
// gnome-shell; whenever Mutter configures a touchpad (tap-to-click, send-events)
// it also enables three-finger drag on that device.
//
// Remove: rm ~/.config/systemd/user/org.gnome.Shell@.service.d/three-finger-drag.conf
// (from a text console with Ctrl+Alt+F3 if GNOME won't start), then log in again.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdlib.h>
#include <libinput.h>

// Apps launched from GNOME Shell inherit its environment; keep them unhooked.
__attribute__((constructor)) static void drop_preload(void) { unsetenv("LD_PRELOAD"); }

static void enable_3fg_drag(struct libinput_device *dev) {
    if (dev && libinput_device_config_3fg_drag_get_finger_count(dev) >= 3 &&
        libinput_device_config_3fg_drag_get_enabled(dev) != LIBINPUT_CONFIG_3FG_DRAG_ENABLED_3FG)
        libinput_device_config_3fg_drag_set_enabled(dev, LIBINPUT_CONFIG_3FG_DRAG_ENABLED_3FG);
}

enum libinput_config_status
libinput_device_config_tap_set_enabled(struct libinput_device *dev, enum libinput_config_tap_state enable) {
    static enum libinput_config_status (*real)(struct libinput_device *, enum libinput_config_tap_state);
    if (!real) real = dlsym(RTLD_NEXT, "libinput_device_config_tap_set_enabled");
    enable_3fg_drag(dev);
    return real(dev, enable);
}

enum libinput_config_status
libinput_device_config_send_events_set_mode(struct libinput_device *dev, uint32_t mode) {
    static enum libinput_config_status (*real)(struct libinput_device *, uint32_t);
    if (!real) real = dlsym(RTLD_NEXT, "libinput_device_config_send_events_set_mode");
    enable_3fg_drag(dev);
    return real(dev, mode);
}
