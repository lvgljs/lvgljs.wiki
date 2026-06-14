# Upgrade lv_conf*.h task

Update `deps/lv_conf_sim.h` and `deps/lv_conf_device.h` for LVGL v9.5.0 (`deps/lvgl/lv_conf_template.h`).

Editing rules: [plan-conventions](rules/plan-conventions).

Old upstream template: `deps/lvgl` @ tag **v8.2.0**

```bash
cd deps/lvgl
git show v8.2.0:lv_conf_template.h > ../../doc/vibe/lv_conf_template.v8.h
```

## Sources

| File | Role |
|------|------|
| `doc/vibe/lv_conf_template.v8.h` | LVGL v8.2.0 upstream defaults |
| `doc/vibe/lv_conf_sim.v8.h` | Simulator config before upgrade (backup of old `deps/lv_conf_sim.h`) |
| `doc/vibe/lv_conf_device.v8.h` | Device config before upgrade (backup of old `deps/lv_conf_device.h`) |
| `deps/lvgl/lv_conf_template.h` | LVGL v9.5.0 skeleton for new `deps/lv_conf_*.h` |

**Rule:** Do not invent overrides. For each target file, apply **only** the `#define` differences between its v8 backup and `lv_conf_template.v8.h` (sim and device are diffed separately).

## Steps

1. **Keep v8 backups:** Ensure `doc/vibe/lv_conf_sim.v8.h` and `doc/vibe/lv_conf_device.v8.h` match the pre-upgrade project files. Refresh from `deps/lv_conf_*.h` before overwriting if needed.

2. **v9 baseline:** Copy `deps/lvgl/lv_conf_template.h` to `deps/lv_conf_sim.h` and `deps/lv_conf_device.h` unchanged. Commit when done; do not push.

3. Update `deps/lv_conf_sim.h` and `deps/lv_conf_device.h` by reference to `doc/vibe/lv_conf_sim.v8.h` and `doc/vibe/lv_conf_device.v8.h`, the changes should be minimal

4. **Build sim** (`BUILD_LVGL_SIMULATOR=ON`); fix compile errors from v8 macros removed in v9 (see skip list below).
