#!/usr/bin/env python3
"""Convert the reusable routing part of a Mihomo/Clash YAML to Shadowrocket."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
from typing import Any

import yaml


RAW = "https://raw.githubusercontent.com"
# Same categories as the Clash geosite database, without unsupported DOMAIN-REGEX.
GEOSITE_MAP = {
    name: f"{RAW}/hoobnn/fly-rule/release/metacubex/geosite/surge/{name}.conf"
    for name in (
        "private", "category-ads-all", "google", "telegram", "twitter",
        "facebook", "github", "cn", "geolocation-cn", "geolocation-!cn",
    )
}
# Shadowrocket uses IP-CIDR for both address families.
IP_RULESETS = {"telegramcidr": "telegram", "cncidr": "cn", "lancidr": "private"}
LOYAL_SOURCES = (
    "https://cdn.jsdelivr.net/gh/Loyalsoldier/clash-rules@release/",
    f"{RAW}/Loyalsoldier/clash-rules/release/",
)


def repair_mojibake(value: Any) -> Any:
    """Repair the UTF-8-as-Latin-1 text present in the source file."""
    if isinstance(value, str):
        for _ in range(2):
            try:
                fixed = value.encode("latin1").decode("utf-8")
            except (UnicodeEncodeError, UnicodeDecodeError):
                break
            if fixed == value:
                break
            value = fixed
        return value
    if isinstance(value, list):
        return [repair_mojibake(item) for item in value]
    if isinstance(value, dict):
        return {
            repair_mojibake(key): repair_mojibake(item)
            for key, item in value.items()
        }
    return value


def build_groups(config: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
    groups: list[str] = []
    names: dict[str, str] = {}
    for group in config.get("proxy-groups", []):
        name = str(group["name"])
        names[name] = name
        policies: list[str] = []
        for item in group.get("proxies", []):
            policy = str(item)
            # The source YAML deliberately contains no complete proxy definitions.
            if policy not in {"DIRECT", "REJECT"}:
                policy = "PROXY"
            if policy not in policies:
                policies.append(policy)
        if not policies:
            policies = ["PROXY", "DIRECT"]
        groups.append(f"{name} = select,{','.join(policies)}")
    return groups, names


def convert_rule(
    raw_rule: str,
    providers: dict[str, Any],
) -> str | None:
    parts = [part.strip() for part in raw_rule.split(",")]
    kind = parts[0].upper()

    if kind == "MATCH" and len(parts) >= 2:
        return f"FINAL,{parts[1]}"

    if kind == "GEOSITE" and len(parts) >= 3:
        url = GEOSITE_MAP.get(parts[1].lower())
        if not url:
            raise ValueError(f"Unsupported GEOSITE: {parts[1]}")
        return f"RULE-SET,{url},{','.join(parts[2:])}"

    if kind == "RULE-SET" and len(parts) >= 3:
        provider = providers[parts[1]]
        url = provider["url"]
        if url.startswith(LOYAL_SOURCES):
            name = Path(url).stem
            if name == "applications":
                # Desktop process names have no iOS equivalent.
                return None
            if name in IP_RULESETS:
                url = f"{RAW}/MetaCubeX/meta-rules-dat/meta/geo/geoip/classical/{IP_RULESETS[name]}.list"
            elif name in {"reject", "icloud", "apple", "google", "proxy", "direct", "private", "gfw", "tld-not-cn"}:
                url = f"{RAW}/Loyalsoldier/surge-rules/release/ruleset/{name}.txt"
            else:
                raise ValueError(f"Unsupported Loyalsoldier list: {name}")
        elif provider.get("behavior") != "classical" or provider.get("format") != "text":
            raise ValueError(f"Expected a classical text rule set: {parts[1]}")
        return f"RULE-SET,{url},{','.join(parts[2:])}"

    if kind == "IP-CIDR6":
        kind = "IP-CIDR"
        parts[0] = kind

    supported = {
        "DOMAIN",
        "DOMAIN-SUFFIX",
        "DOMAIN-KEYWORD",
        "IP-CIDR",
        "GEOIP",
        "DST-PORT",
        "USER-AGENT",
        "URL-REGEX",
        "PROCESS-NAME",
    }
    if kind not in supported:
        raise ValueError(f"Unsupported rule: {raw_rule}")
    return ",".join(parts)


def render(config: dict[str, Any], source_name: str) -> str:
    groups, _ = build_groups(config)
    providers = config.get("rule-providers", {})
    rules = [
        converted
        for rule in config.get("rules", [])
        if (converted := convert_rule(str(rule), providers)) is not None
    ]

    ipv6 = "true" if config.get("ipv6", False) else "false"
    prefer_ipv6 = "true" if config.get("prefer-ipv6", False) else "false"
    return "\n".join(
        [
            f"# Generated from {source_name} on {date.today().isoformat()}",
            "# 在 Shadowrocket 中添加节点或订阅后，PROXY 会代表可用代理节点。",
            "",
            "[General]",
            "update-url = https://raw.githubusercontent.com/AshCove/proxy-config/main/shadowrocket/local-vps.conf",
            "bypass-system = true",
            "skip-proxy = 192.168.0.0/16,10.0.0.0/8,172.16.0.0/12,localhost,*.local,*.in-addr.arpa,*.ip6.arpa,captive.apple.com",
            "tun-excluded-routes = 10.0.0.0/8,100.64.0.0/10,127.0.0.0/8,169.254.0.0/16,172.16.0.0/12,192.168.0.0/16",
            "dns-server = https://dns.alidns.com/dns-query,https://doh.pub/dns-query,223.5.5.5,119.29.29.29",
            "fallback-dns-server = https://dns.cloudflare.com/dns-query,https://dns.google/dns-query",
            f"ipv6 = {ipv6}",
            f"prefer-ipv6 = {prefer_ipv6}",
            "dns-direct-system = false",
            "icmp-auto-reply = true",
            "private-ip-answer = true",
            "udp-policy-not-supported-behaviour = REJECT",
            "hijack-dns = 8.8.8.8:53,8.8.4.4:53,1.1.1.1:53,1.0.0.1:53,223.5.5.5:53,119.29.29.29:53",
            "block-quic = all-proxy",
            "",
            "[Proxy]",
            "",
            "[Proxy Group]",
            *groups,
            "",
            "[Rule]",
            *rules,
            "",
            "[Host]",
            "*.in-addr.arpa = server:system",
            "*.ip6.arpa = server:system",
            "*.local = server:system",
            "localhost = 127.0.0.1",
            "",
        ]
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path, help="Mihomo/Clash YAML file")
    parser.add_argument("output", type=Path, help="Shadowrocket .conf file")
    args = parser.parse_args()

    config = yaml.safe_load(args.input.read_text(encoding="utf-8"))
    config = repair_mojibake(config)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(config, args.input.name), encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
