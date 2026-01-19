# 配置示例 - 不同 VPS 配置的推荐参数

根据你的 VPS 配置选择合适的参数。

## 🔧 低配 VPS（推荐用于 Claw Cloud 等）

**硬件**: 0.5 CPU + 512 MB 内存

```json
{
  "scanner": {
    "masscan_path": "/usr/bin/masscan",
    "rate": 5000,
    "ports": [1080, 1081, 3128, 8080, 8081, 9050, 9051],
    "timeout": 5,
    "max_ips_per_part": 200000
  },
  "asn": {
    "list_file": "isp_asn_list.txt",
    "progress_file": "asn_progress.json",
    "cidr_cache_dir": "cache/cidr",
    "cidr_api_url": "https://ipinfo.io/AS{asn}",
    "split_large_cidr": true,
    "cidr_split_prefix": 16
  },
  "validator": {
    "check_url": "https://your-validation-api.com/headers",
    "timeout": 10,
    "workers": 30,
    "fast_mode": true,
    "skip_anonymity": true
  },
  "output": {
    "result_dir": "results",
    "log_dir": "logs",
    "temp_dir": "temp"
  },
  "performance": {
    "low_memory_mode": true,
    "memory_threshold_percent": 85
  }
}
```

**预期性能**：
- 单 Part 扫描时长: ~12-15 分钟
- 内存占用: ~250-300 MB
- 建议启用 1GB Swap

---

## ⚙️ 中配 VPS

**硬件**: 1 CPU + 1 GB 内存

```json
{
  "scanner": {
    "masscan_path": "/usr/bin/masscan",
    "rate": 10000,
    "ports": [1080, 1081, 3128, 8080, 8081, 9050, 9051],
    "timeout": 5,
    "max_ips_per_part": 500000
  },
  "asn": {
    "list_file": "isp_asn_list.txt",
    "progress_file": "asn_progress.json",
    "cidr_cache_dir": "cache/cidr",
    "cidr_api_url": "https://ipinfo.io/AS{asn}",
    "split_large_cidr": true,
    "cidr_split_prefix": 16
  },
  "validator": {
    "check_url": "https://your-validation-api.com/headers",
    "timeout": 10,
    "workers": 100,
    "fast_mode": true,
    "skip_anonymity": false
  },
  "output": {
    "result_dir": "results",
    "log_dir": "logs",
    "temp_dir": "temp"
  },
  "performance": {
    "low_memory_mode": false,
    "memory_threshold_percent": 80
  }
}
```

**预期性能**：
- 单 Part 扫描时长: ~18-20 分钟
- 内存占用: ~400-500 MB

---

## 🚀 高配 VPS

**硬件**: 2+ CPU + 2+ GB 内存

```json
{
  "scanner": {
    "masscan_path": "/usr/bin/masscan",
    "rate": 30000,
    "ports": [1080, 1081, 3128, 8080, 8081, 9050, 9051],
    "timeout": 5,
    "max_ips_per_part": 1000000
  },
  "asn": {
    "list_file": "isp_asn_list.txt",
    "progress_file": "asn_progress.json",
    "cidr_cache_dir": "cache/cidr",
    "cidr_api_url": "https://ipinfo.io/AS{asn}",
    "split_large_cidr": true,
    "cidr_split_prefix": 16
  },
  "validator": {
    "check_url": "https://your-validation-api.com/headers",
    "timeout": 10,
    "workers": 200,
    "fast_mode": false,
    "skip_anonymity": false
  },
  "output": {
    "result_dir": "results",
    "log_dir": "logs",
    "temp_dir": "temp"
  },
  "performance": {
    "low_memory_mode": false,
    "memory_threshold_percent": 70
  }
}
```

**预期性能**：
- 单 Part 扫描时长: ~10-12 分钟
- 内存占用: ~800-1000 MB

---

## 📊 参数说明

### scanner 部分

| 参数 | 说明 | 推荐值 |
|------|------|--------|
| `rate` | Masscan 扫描速率（packets/sec）| 低配: 5000, 中配: 10000, 高配: 30000+ |
| `ports` | 要扫描的端口列表 | SOCKS5 常见端口 |
| `timeout` | 扫描超时时间（秒）| 5 |
| `max_ips_per_part` | 每个 Part 的最大 IP 数量 | 低配: 200000, 中配: 500000, 高配: 1000000 |

### asn 部分

| 参数 | 说明 | 推荐值 |
|------|------|--------|
| `split_large_cidr` | 是否拆分大 CIDR | true |
| `cidr_split_prefix` | 拆分为多大的子网 | 16 (表示 /16，65536 IP) |

### validator 部分

| 参数 | 说明 | 推荐值 |
|------|------|--------|
| `check_url` | 验证接口 URL | 你的 httpbin 类似服务 |
| `workers` | 验证并发数 | 低配: 30, 中配: 100, 高配: 200 |
| `fast_mode` | 快速模式（跳过部分检测）| 低配: true, 其他: false |
| `skip_anonymity` | 跳过匿名度检测 | 低配: true, 其他: false |

### performance 部分

| 参数 | 说明 | 推荐值 |
|------|------|--------|
| `low_memory_mode` | 低内存模式 | 低配: true, 其他: false |
| `memory_threshold_percent` | 内存使用阈值 | 80-85 |

---

## 🎯 如何选择配置

### 1. 确定你的 VPS 配置

```bash
# 查看 CPU
lscpu | grep "CPU(s)"

# 查看内存
free -h

# 查看带宽（运行一段时间后）
iftop
```

### 2. 从保守配置开始

建议先使用低配参数测试，然后根据实际情况调整：

```bash
# 测试单个 ASN
python3 scheduler.py --mode once

# 观察资源使用
htop
```

### 3. 逐步优化

如果 VPS 资源充足，可以逐步提高：
- `rate`: 每次提高 5000
- `max_ips_per_part`: 每次提高 100000
- `workers`: 每次提高 20-50

### 4. 监控指标

关注以下指标：
- **CPU 使用率**: < 80%
- **内存使用率**: < 85%
- **网络流量**: 不触发 ISP 限制
- **扫描成功率**: > 95%

---

## ⚠️ 注意事项

1. **避免触发风控**：`rate` 不要设置过高
2. **内存不足**：启用 Swap 或降低 `max_ips_per_part`
3. **CPU 瓶颈**：降低 `workers` 和 `rate`
4. **网络不稳定**：增加 `timeout`

---

## 🔄 快速切换配置

```bash
# 备份当前配置
cp config.json config.json.backup

# 使用低配配置
cp config_examples/low.json config.json

# 使用高配配置
cp config_examples/high.json config.json
```
