#include "quota_service.hpp"
#include "bsp/esp-bsp.h"
#include "esp_brookesia.hpp"
#include "esp_log.h"
#include "esp_heap_caps.h"
#include "launcher_apps.hpp"
#include "bluetooth_service.hpp"
#include "codex_micro_app.hpp"
#include "system_service.hpp"
#include "fitness_app.hpp"
#include "audio_apps.hpp"
#include "app_navigation.hpp"
#include "assistant_service.hpp"
#include "shared_audio.hpp"
#include "ui_assets.h"
#include "dark/stylesheet.hpp"
#include <ctime>

using namespace esp_brookesia::systems::phone;
using esp_brookesia::gui::LvLock;
using esp_brookesia::gui::LvLockGuard;

namespace {
constexpr char TAG[] = "launcher";
Phone *phone;
lv_obj_t *splash;
lv_timer_t *status_timer;
bool brightness_restored = false;
int app_ids[3] = {-1, -1, -1};

void navigateApps(lv_timer_t *)
{
    AppTarget target;
    if (AppNavigation::poll(target)) {
        const int id = app_ids[static_cast<int>(target)];
        const esp_brookesia::systems::base::Context::AppEventData event = {
            id, esp_brookesia::systems::base::Context::AppEventType::START, nullptr
        };
        if (id >= esp_brookesia::systems::base::App::APP_ID_MIN && !phone->sendAppEvent(&event)) {
            ESP_LOGW(TAG, "Requested application could not start");
        }
    }
}

void updateStatus(lv_timer_t *)
{
    static unsigned updates = 0;
    if (++updates % 60 == 0) {
        ESP_LOGI(TAG, "Heap: internal=%u DMA-largest=%u PSRAM=%u UI-stack-free=%u",
                 static_cast<unsigned>(heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT)),
                 static_cast<unsigned>(heap_caps_get_largest_free_block(MALLOC_CAP_DMA)),
                 static_cast<unsigned>(heap_caps_get_free_size(MALLOC_CAP_SPIRAM)),
                 static_cast<unsigned>(uxTaskGetStackHighWaterMark(nullptr)));
    }
    auto status = SystemService::instance().snapshot();
    auto *bar = phone->getDisplay().getStatusBar();
    const int wifi_state = status.state == SystemService::NetworkState::Connected ?
        (status.rssi >= -60 ? 3 : status.rssi >= -75 ? 2 : 1) : 0;
    bar->setWifiIconState(wifi_state);
    if (SystemService::timeValid()) {
        const time_t now = time(nullptr);
        tm local = {};
        localtime_r(&now, &local);
        bar->setClock(local.tm_hour, local.tm_min);
    }
    if (status.ready && !brightness_restored) {
        const esp_err_t err = bsp_display_brightness_set(status.brightness);
        brightness_restored = err == ESP_OK;
        if (err != ESP_OK) ESP_LOGW(TAG, "Brightness restore: %s", esp_err_to_name(err));
    }
}

void startDesktop(lv_timer_t *timer)
{
    // This callback runs under the LVGL adapter lock.
    if (!phone->begin()) {
        ESP_LOGE(TAG, "Desktop initialization failed");
        lv_timer_delete(timer);
        return;
    }
    // Device information remains reachable from Settings so the desktop keeps a calmer three-app first page.
    for (auto kind : {LauncherApp::Kind::Settings, LauncherApp::Kind::Clock, LauncherApp::Kind::Network}) {
        auto *app = new LauncherApp(kind);
        const int id = phone->installApp(app);
        if (kind == LauncherApp::Kind::Settings) app_ids[static_cast<int>(AppTarget::Settings)] = id;
        if (id < esp_brookesia::systems::base::App::APP_ID_MIN) {
            ESP_LOGE(TAG, "App installation failed");
            delete app;
        }
    }
    auto *codex_app = new CodexMicroApp();
    app_ids[static_cast<int>(AppTarget::Codex)] = phone->installApp(codex_app);
    if (app_ids[static_cast<int>(AppTarget::Codex)] < esp_brookesia::systems::base::App::APP_ID_MIN) {
        ESP_LOGE(TAG, "Codex Micro installation failed");
        delete codex_app;
    }
    auto *fitness_app = new FitnessApp();
    if (phone->installApp(fitness_app) < esp_brookesia::systems::base::App::APP_ID_MIN) {
        ESP_LOGE(TAG, "Fitness installation failed");
        delete fitness_app;
    }
    auto *assistant_app = new AudioApp();
    app_ids[static_cast<int>(AppTarget::Assistant)] = phone->installApp(assistant_app);
    if (app_ids[static_cast<int>(AppTarget::Assistant)] < esp_brookesia::systems::base::App::APP_ID_MIN) {
        ESP_LOGE(TAG, "Assistant installation failed");
        delete assistant_app;
    }
    lv_timer_create(navigateApps, 50, nullptr);
    // Hide the unimplemented battery gauge instead of displaying an invented charge level.
    phone->getDisplay().getStatusBar()->hideBatteryIcon();
    phone->getDisplay().getStatusBar()->setClockFormat(StatusBar::ClockFormat::FORMAT_24H);
    status_timer = lv_timer_create(updateStatus, 1000, nullptr);
    updateStatus(status_timer);
    if (splash && splash != lv_screen_active()) lv_obj_delete(splash);
    splash = nullptr;
    lv_timer_delete(timer);
}

void animateBootProgress(void *object, int32_t value)
{
    lv_arc_set_value(static_cast<lv_obj_t *>(object), value);
}
}

extern "C" void app_main()
{
    heap_caps_malloc_extmem_enable(0);
    ESP_ERROR_CHECK(SystemService::instance().start());
    bsp_display_cfg_t display_config = {};
    display_config.lv_adapter_cfg = ESP_LV_ADAPTER_DEFAULT_CONFIG();
    display_config.lv_adapter_cfg.task_stack_size = 16384;
    display_config.lv_adapter_cfg.task_core_id = 1;
    display_config.rotation = ESP_LV_ADAPTER_ROTATE_0;
    display_config.tear_avoid_mode = ESP_LV_ADAPTER_TEAR_AVOID_MODE_NONE;
    auto *display = bsp_display_start_with_config(&display_config);
    if (!display) { ESP_LOGE(TAG, "Display initialization failed"); return; }
    auto *touch = bsp_display_get_input_dev();
    const esp_err_t audio_result = shared_audio::init();
    if (audio_result != ESP_OK) ESP_LOGW(TAG, "Shared audio unavailable: %s", esp_err_to_name(audio_result));
    ESP_ERROR_CHECK(BluetoothService::instance().start());
    ESP_ERROR_CHECK(QuotaService::instance().start());
    ESP_ERROR_CHECK(AppNavigation::initialize() ? ESP_OK : ESP_ERR_NO_MEM);
    ESP_ERROR_CHECK(AssistantService::instance().initialize());
    LvLock::registerCallbacks([](int timeout) { return bsp_display_lock(timeout) == ESP_OK; }, []() { bsp_display_unlock(); return true; });
    LvLockGuard guard;
    splash = lv_obj_create(nullptr);
    lv_obj_remove_style_all(splash);
    lv_obj_set_style_bg_color(splash, lv_color_hex(0x050A18), 0);
    auto *boot_texture = lv_image_create(splash);
    lv_image_set_src(boot_texture, &boot_pattern);
    lv_obj_set_size(boot_texture, 360, 360);
    lv_image_set_inner_align(boot_texture, LV_IMAGE_ALIGN_CENTER);
    lv_obj_center(boot_texture);
    lv_obj_remove_flag(boot_texture, LV_OBJ_FLAG_CLICKABLE);
    auto *boot_arc = lv_arc_create(splash);
    lv_obj_set_size(boot_arc, 238, 238);
    lv_obj_center(boot_arc);
    lv_arc_set_range(boot_arc, 0, 100);
    lv_arc_set_value(boot_arc, 0);
    lv_arc_set_bg_angles(boot_arc, 218, 322);
    lv_arc_set_angles(boot_arc, 218, 218);
    lv_obj_set_style_arc_width(boot_arc, 2, LV_PART_MAIN);
    lv_obj_set_style_arc_color(boot_arc, lv_color_hex(0x24405A), LV_PART_MAIN);
    lv_obj_set_style_arc_opa(boot_arc, LV_OPA_90, LV_PART_MAIN);
    lv_obj_set_style_arc_width(boot_arc, 4, LV_PART_INDICATOR);
    lv_obj_set_style_arc_color(boot_arc, lv_color_hex(0x77F3E0), LV_PART_INDICATOR);
    lv_obj_set_style_arc_opa(boot_arc, LV_OPA_COVER, LV_PART_INDICATOR);
    lv_obj_set_style_arc_rounded(boot_arc, true, LV_PART_INDICATOR);
    lv_obj_set_style_bg_opa(boot_arc, LV_OPA_TRANSP, LV_PART_KNOB);
    lv_obj_remove_flag(boot_arc, LV_OBJ_FLAG_CLICKABLE);
    lv_anim_t boot_animation;
    lv_anim_init(&boot_animation);
    lv_anim_set_var(&boot_animation, boot_arc);
    lv_anim_set_exec_cb(&boot_animation, animateBootProgress);
    lv_anim_set_values(&boot_animation, 0, 100);
    lv_anim_set_duration(&boot_animation, 1050);
    lv_anim_set_path_cb(&boot_animation, lv_anim_path_ease_out);
    lv_anim_start(&boot_animation);
    auto *brand = lv_label_create(splash);
    lv_obj_set_style_text_font(brand, &lv_font_montserrat_48, 0);
    lv_obj_set_style_text_color(brand, lv_color_hex(0x77F3E0), 0);
    lv_label_set_text(brand, "WAVE");
    lv_obj_align(brand, LV_ALIGN_CENTER, 0, -18);
    auto *mode = lv_label_create(splash);
    lv_obj_set_style_text_font(mode, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(mode, lv_color_hex(0x77F3E0), 0);
    lv_label_set_text(mode, "ORBITAL SYSTEM");
    lv_obj_align(mode, LV_ALIGN_CENTER, 0, 22);
    auto *hint = lv_label_create(splash);
    lv_obj_set_style_text_font(hint, &ui_font, 0);
    lv_obj_set_style_text_color(hint, lv_color_hex(0xAAB9CB), 0);
    lv_label_set_text(hint, "正在启动应用桌面");
    lv_obj_align(hint, LV_ALIGN_CENTER, 0, 48);
    auto *meta = lv_label_create(splash);
    lv_obj_set_style_text_font(meta, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(meta, lv_color_hex(0x6B8AA6), 0);
    lv_label_set_text(meta, "ESP32-S3  /  360  /  01");
    lv_obj_align(meta, LV_ALIGN_BOTTOM_MID, 0, -24);
    lv_screen_load(splash);
    ESP_ERROR_CHECK(bsp_display_backlight_on());
    phone = new Phone(display);
    phone->setTouchDevice(touch);
    static Stylesheet stylesheet(STYLESHEET_360_360_DARK);
    if (!phone->addStylesheet(&stylesheet) || !phone->activateStylesheet(&stylesheet)) {
        ESP_LOGE(TAG, "Stylesheet initialization failed");
        lv_label_set_text(hint, "桌面样式加载失败");
        return;
    }
    lv_timer_create(startDesktop, 1200, nullptr);
}
