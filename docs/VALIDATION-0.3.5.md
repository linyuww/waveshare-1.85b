# 固件 0.3.5 最终验证记录

目标板为 Waveshare ESP32-S3-Touch-LCD-1.85B，ESP-IDF 5.5.3，串口 COM5。升级使用三个独立分区文件，保留了 NVS、Wi‑Fi 和设备设置，没有再次全擦除。

## 构建与烧录

- `powershell -ExecutionPolicy Bypass -File scripts/build.ps1` 成功，应用镜像通过分区容量检查并生成合并镜像。
- `python scripts/verify_artifacts.py` 通过，版本为 `0.3.5`，三个分区的 SHA-256、偏移和 NVS 区域检查均通过。
- `powershell -ExecutionPolicy Bypass -File scripts/flash.ps1 -Port COM5` 成功，bootloader、分区表和应用镜像均通过设备端 hash 校验。
- 启动日志确认 `App version: 0.3.5`，ESP32-S3、8 MiB PSRAM、LCD、触摸和 ES8311 初始化正常。
- 开机界面使用 Blueprint Orbit 静态图案和 LVGL 扫描进度弧，真机启动后进入桌面正常。

## BLE 验证

- 广播名 `Codex Micro`，服务 `0x1812`，VID `303A`，PID `8360`，Report ID `6`。
- Windows 扫描可见设备，配对后串口出现 `connected`、`encryption status=0 encrypted=1`、Input/Battery 订阅和 `MTU=128`。
- `hidapi` 枚举到正确接口，Usage Page `FF00`，制造商 `OpenAI`，产品 `Codex Micro`。
- `python scripts/verify_hid.py --seconds 120` 完成 60 次 `sys.version` / `device.status` 往返，全部响应匹配，版本均为 `0.3.5`。
- 120 秒串口启动监控中保持系统运行，没有 panic、Guru Meditation、assert、HCI timeout 或异常重启。完整 HID 回归日志保存在 `logs/ble-ui-redesign-v0.3.5.log`。
- 本轮启动画面更新后的短 HID 回归为 15 次连续往返，全部通过，电量状态正常返回。

## Windows 主机恢复步骤

这次重新配对失败的直接原因是 Windows 蓝牙无线电和旧发现会话卡住。切换一次无线电后恢复正常，固件本身不需要改动：

```powershell
python scripts/recover_windows_ble.py
```

如果仍然有旧的 `Codex Micro` 记录，再从 Windows 蓝牙设置移除该记录，在设备端执行 USB 控制台命令 `ble pair` 清除 NimBLE 配对密钥，然后重新添加设备。`recover_windows_ble.py` 只切换主机无线电，不删除配对和 Wi‑Fi。

## 网络与其他启动检查

- 已保存的 2.4 GHz Wi‑Fi 自动连接并获得 IP `192.168.31.168`。
- 百度 HTTPS 探测返回 `ESP_OK / HTTP 200`，证书验证通过。
- 额度 HTTP 轮询遇到部分 `Connection reset by peer`，这是当前测试网络或代理端的连接策略，不影响 BLE HID RPC。网络测试页已实现百度 `DIRECT` 与 Google `PROXY` 两个独立探测舱，页面预览见 `.cache/ui-preview/network-round.png`。

## GATT 兼容性决策

曾尝试加入 Battery Service 的 External Report Reference 和修改 HID Information flags。该组合在当前 Windows 主机上会导致重新配对失败或 HID 接口不枚举，因此最终保留已验证可工作的 GATT 布局，仅保留加密读写、1M PHY、MTU 128、Just Works Secure Connections 和项目自定义 OUTPUT RPC 处理。后续更换主机或适配器时可单独复测这些可选兼容项。
