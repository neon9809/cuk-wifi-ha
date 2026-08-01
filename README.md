# cuk-wifi-ha

[![View in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=neon9809&repository=cuk-wifi-ha&category=integration)
[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start?domain=cuk_wifi_ha)

`cuk-wifi-ha` 是一个 Home Assistant 自定义集成，用来解码 `ha_xiaomi_home` 暴露出的酷态科端口原始 `uint32` 数值，并生成可直接使用的电压、电流、功率、协议和端口占用状态实体。

## 适用范围

本项目当前只适用于以下组合场景：

- 充电器型号：`CUKTECH TA1208`
- 显示屏型号：`AP01 万象屏`
- 接入方式：通过小米官方 `Xiaomi Home` / `ha_xiaomi_home` 集成接入 Home Assistant
- 数据来源：Xiaomi Home 已经在 HA 中暴露出各端口的原始数值传感器

如果你的设备型号、固件、配件组合或上游实体命名方式不同，本项目不保证可用。

## 项目目标

- 复用官方小米 Home Assistant 集成已经拿到的 Wi-Fi 数据
- 不修改 `ha_xiaomi_home` 源码
- 将原始十进制 `uint32` 数值解码为可读实体
- 在 HA 中生成一个新的虚拟设备来承载派生实体

## 解码规则

原始值是一个 4 字节小端序 `uint32`：

| 字节 | 含义 | 说明 |
| --- | --- | --- |
| `b0` | `in_use` | `0` 表示空闲，非零表示有负载 |
| `b1` | `protocol_code` | 协议编码 |
| `b2` | 电流 | 实际电流 `= b2 / 10.0` 安 |
| `b3` | 电压 | 实际电压 `= b3 / 10.0` 伏 |

功率计算方式：

```text
power = (b2 / 10.0) * (b3 / 10.0)
```

例如：

```text
4864 = 0x00001300
bytes(LE) = [0x00, 0x13, 0x00, 0x00]
```

这表示端口空闲，无负载，功率为 `0W`。

## 当前生成的实体

每个端口 `C1`、`C2`、`C3`、`A` 会生成以下实体：

- `voltage`
- `current`
- `power`
- `protocol`
- `raw_hex`
- `supported_protocols`（可选：仅配置了对应的握手协议传感器后才有数据，否则保持不可用）
- `binary_sensor.in_use`

## 安装

### 通过 HACS 安装

本集成已收录在 HACS 默认商店，推荐通过 HACS 安装：

1. 点击下方按钮在 HACS 中打开本仓库，然后点击「下载」：

   [![View in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=neon9809&repository=cuk-wifi-ha&category=integration)

2. 下载完成后重启 Home Assistant。
3. 点击下方按钮一键进入配置流程，依次选择来自 `Xiaomi Home` 的四个原始传感器：

   [![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start?domain=cuk_wifi_ha)

### 手动安装

1. 将仓库中的 `custom_components/cuk_wifi_ha` 复制到你的 Home Assistant 配置目录：

   ```text
   config/custom_components/cuk_wifi_ha
   ```

2. 重启 Home Assistant。
3. 进入 `设置 -> 设备与服务 -> 添加集成`。
4. 搜索 `CUK WiFi HA`。
5. 依次选择来自 `Xiaomi Home` 的四个原始传感器：
   - `C1 raw sensor`
   - `C2 raw sensor`
   - `C3 raw sensor`
   - `A raw sensor`
6. （可选）选择握手协议传感器，用于生成各端口的 `supported_protocols`（支持的协议）实体：
   - `C1/C2 handshake sensor`（可选）
   - `C3/A handshake sensor`（可选）

> 握手传感器为可选输入。未配置时，对应的 `supported_protocols` 实体保持不可用（`unavailable`），其余实体不受影响。

## 使用说明

配置完成后，HA 中会出现一个新的虚拟设备，设备下包含解码后的端口实体。

推荐将以下原始实体作为输入：

- `sensor.xxx_port_one_info...` 对应 `C1`
- `sensor.xxx_port_two_info...` 对应 `C2`
- `sensor.xxx_port_three_info...` 对应 `C3`
- `sensor.xxx_port_four_info...` 对应 `A`

具体实体 ID 以你自己的 Xiaomi Home 集成为准。

如需生成各端口的 `supported_protocols`（支持的协议）实体，可在配置中额外选择对应的握手协议传感器（可选字段）：

- `sensor.xxx_port_one_info...` 的握手传感器对应 `C1/C2 handshake`
- `sensor.xxx_port_three_info...` 的握手传感器对应 `C3/A handshake`

握手协议为一个 32 位数值，高 16 位属于前一个端口（`C1`/`C3`），低 16 位属于后一个端口（`C2`/`A`），每一位表示该端口支持的一种协议编码。

## 协议映射

当前内置的协议编码映射：

| 编码 | 协议 |
| --- | --- |
| `0x01` | `pd` |
| `0x02` | `dcp` |
| `0x03` | `pd` |
| `0x05` | `pd` |
| `0x06` | `pd` |
| `0x08` | `pd_pps` |
| `0x0A` | `pd_fixed` |
| `0x30` | `pd` |
| `0x60` | `usb_a` |
| `0x70` | `usb_a_qc` |
| `0x80` | `pd` |

未知编码会显示为 `unknown_0xXX`。

## 开发

### 目录结构

```text
custom_components/cuk_wifi_ha/
  __init__.py
  binary_sensor.py
  config_flow.py
  const.py
  runtime.py
  decoder.py
  entity.py
  manifest.json
  sensor.py
  strings.json
  translations/zh-Hans.json
```

### 本地测试

项目内包含纯 Python 的解码单元测试：

```bash
pytest tests
```

## 路线图

- 增加 HACS 发布说明
- 持续验证不同固件版本下的协议编码差异

## 致谢

- 感谢 Home Assistant 社区和 `ha_xiaomi_home` 讨论区对原始数据字段问题的分析
- 感谢社区对 TA1208/AP01 端口编码规则的逆向验证

## License

MIT
