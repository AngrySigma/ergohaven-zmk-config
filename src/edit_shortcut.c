/* SPDX-License-Identifier: MIT */

#include <errno.h>
#include <zephyr/device.h>
#include <zephyr/logging/log.h>
#include <drivers/behavior.h>
#include <dt-bindings/zmk/modifiers.h>
#include <zmk/behavior.h>
#include <zmk/events/keycode_state_changed.h>

#if DT_HAS_COMPAT_STATUS_OKAY(personal_behavior_edit_shortcut) || \
    DT_HAS_COMPAT_STATUS_OKAY(personal_behavior_edit_mode_toggle)

LOG_MODULE_DECLARE(zmk, CONFIG_ZMK_LOG_LEVEL);

/* Deliberately independent of typing layers and literal modifier keys.
 * Editing mode starts in Control mode after a reboot. */
static bool mac_editing;

#define DT_DRV_COMPAT personal_behavior_edit_shortcut

struct edit_shortcut_config {
    uint32_t keycode;
};

struct edit_shortcut_data {
    uint32_t pressed_keycode;
    bool pressed;
};

static int edit_pressed(struct zmk_behavior_binding *binding,
                        struct zmk_behavior_binding_event event) {
    const struct device *dev = zmk_behavior_get_binding(binding->behavior_dev);
    const struct edit_shortcut_config *cfg = dev->config;
    struct edit_shortcut_data *data = dev->data;

    if (data->pressed) {
        return -EBUSY;
    }

    /* Latch the modifier at press time so changing mode while this key is held
     * still releases exactly the keycode that was originally pressed. */
    data->pressed_keycode = mac_editing ? LG(cfg->keycode) : LC(cfg->keycode);
    data->pressed = true;
    int ret = raise_zmk_keycode_state_changed_from_encoded(data->pressed_keycode, true,
                                                          event.timestamp);
    if (ret < 0) {
        data->pressed = false;
    }
    return ret;
}

static int edit_released(struct zmk_behavior_binding *binding,
                         struct zmk_behavior_binding_event event) {
    const struct device *dev = zmk_behavior_get_binding(binding->behavior_dev);
    struct edit_shortcut_data *data = dev->data;

    if (!data->pressed) {
        return ZMK_BEHAVIOR_OPAQUE;
    }
    data->pressed = false;
    return raise_zmk_keycode_state_changed_from_encoded(data->pressed_keycode, false,
                                                       event.timestamp);
}

static const struct behavior_driver_api edit_api = {
    .binding_pressed = edit_pressed,
    .binding_released = edit_released,
};

#define EDIT_INST(n)                                                                               \
    static const struct edit_shortcut_config edit_cfg_##n = {.keycode = DT_INST_PROP(n, keycode)}; \
    static struct edit_shortcut_data edit_data_##n;                                               \
    BEHAVIOR_DT_INST_DEFINE(n, NULL, NULL, &edit_data_##n, &edit_cfg_##n, POST_KERNEL,                \
                            CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &edit_api);

DT_INST_FOREACH_STATUS_OKAY(EDIT_INST)

#undef DT_DRV_COMPAT
#define DT_DRV_COMPAT personal_behavior_edit_mode_toggle

static int mode_pressed(struct zmk_behavior_binding *binding,
                        struct zmk_behavior_binding_event event) {
    mac_editing = !mac_editing;
    LOG_INF("Editing shortcuts: %s", mac_editing ? "Command" : "Control");
    return ZMK_BEHAVIOR_OPAQUE;
}

static int mode_released(struct zmk_behavior_binding *binding,
                         struct zmk_behavior_binding_event event) {
    return ZMK_BEHAVIOR_OPAQUE;
}

static const struct behavior_driver_api mode_api = {
    .binding_pressed = mode_pressed,
    .binding_released = mode_released,
};

#define MODE_INST(n)                                                                               \
    BEHAVIOR_DT_INST_DEFINE(n, NULL, NULL, NULL, NULL, POST_KERNEL,                                \
                            CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &mode_api);

DT_INST_FOREACH_STATUS_OKAY(MODE_INST)

#endif
