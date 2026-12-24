# Shadowrocket 配置生成说明

本目录中的 `clash_to_shadowrocket.py` 用于把 Mihomo/Clash YAML 的分流规则转换为 Shadowrocket `.conf` 配置。

## 环境要求

- Python 3.8 或更高版本
- PyYAML

安装 PyYAML：

```powershell
python -m pip install PyYAML
```

## 生成配置

在项目根目录运行以下命令，WSL 中可将 `python` 换为 `python3`。

```powershell
python shadowrocket/clash_to_shadowrocket.py local-vps.yaml shadowrocket/local-vps.conf
```

参数说明：

```text
python shadowrocket/clash_to_shadowrocket.py <Clash YAML 输入文件> <Shadowrocket CONF 输出文件>
```

例如，转换其他 Clash 配置：

```powershell
python shadowrocket/clash_to_shadowrocket.py clash/example.yaml shadowrocket/example.conf
```

成功后终端会显示：

```text
Wrote shadowrocket\local-vps.conf
```

生成的配置文件位于：

```text
shadowrocket/local-vps.conf
```

## Shadowrocket 使用方法

1. 将 `local-vps.conf` 发送到 iPhone，或在推送到 `main` 后用下面的 Raw URL 导入 Shadowrocket。

   ```text
   https://raw.githubusercontent.com/AshCove/proxy-config/main/shadowrocket/local-vps.conf
   ```

   不要使用包含 `/blob/` 的 GitHub 文件浏览页面地址。
2. 在 Shadowrocket 中添加自己的代理节点或订阅。
3. 将生成的配置设为当前配置。
4. 根据需要在策略组中选择 `PROXY`、`DIRECT` 或 `REJECT`。

配置的 `[General]` 中已经包含同一个 Raw 地址作为 `update-url`，后续可以直接在 Shadowrocket 中更新配置。

源 `local-vps.yaml` 没有完整的服务器地址、UUID 等节点参数，因此生成配置中的 `[Proxy]` 为空。`PROXY` 代表在 Shadowrocket 中另外添加的节点或订阅。

## 转换内容

脚本会：

- 修复源 YAML 中 UTF-8 错误解码造成的中文及 Emoji 乱码。
- 转换代理策略组。
- 保留域名、IP、端口、GEOIP 和最终兜底规则。
- 将 `MATCH` 转换为 Shadowrocket 的 `FINAL`。
- 按原顺序将 `GEOSITE` 映射到 [fly-rule 的 MetaCubeX 分类](https://github.com/hoobnn/fly-rule)，跳过不兼容的 `DOMAIN-REGEX` 条目。
- 将 Loyalsoldier 的域名集映射到[同名 RULE-SET 文本](https://github.com/Loyalsoldier/surge-rules)。例如，`GEOSITE,google` 和 `RULE-SET,google` 使用不同的来源和策略。
- IPv4 和 IPv6 都使用 `IP-CIDR`。Telegram、中国和局域网地址使用 [MetaCubeX 的 IP 文本列表](https://github.com/MetaCubeX/meta-rules-dat/tree/meta/geo/geoip/classical)，和 Clash 的 Loyalsoldier 列表可能存在差异，保留原有的 `GEOIP,CN` 兜底。
- 保留自定义金融、券商、AI 和屏蔽更新规则集。

iOS 跳过桌面进程规则集 `applications`。DNS 沿用 Shadowrocket 模板，未移植 Clash 的 Fake-IP 和按 GEOSITE 分流的 DNS 策略。

## 修改配置后重新生成

每次修改 `local-vps.yaml` 后，重新执行：

```powershell
python shadowrocket/clash_to_shadowrocket.py local-vps.yaml shadowrocket/local-vps.conf
```

该命令会覆盖原来的 `shadowrocket/local-vps.conf`。
